-- Market Outlook Intelligence: PostgreSQL initial schema migration v1
-- Apply through a migration runner (e.g. Alembic); review before production use.
BEGIN;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE SCHEMA IF NOT EXISTS moi;
SET search_path TO moi, public;

CREATE TABLE institutions (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), name VARCHAR(150) NOT NULL UNIQUE,
 institution_type VARCHAR(50), website_url TEXT, country CHAR(2),
 status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active','inactive')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE sources (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
 name VARCHAR(150) NOT NULL, source_type VARCHAR(40) NOT NULL CHECK (source_type IN ('youtube','website','pdf_feed','api','manual')),
 source_url TEXT NOT NULL, external_source_id VARCHAR(255), content_types JSONB NOT NULL DEFAULT '[]',
 monitoring_frequency VARCHAR(30) NOT NULL DEFAULT 'daily', scope_config JSONB NOT NULL DEFAULT '{}',
 priority SMALLINT NOT NULL DEFAULT 3 CHECK (priority BETWEEN 1 AND 5), is_active BOOLEAN NOT NULL DEFAULT TRUE,
 last_checked_at TIMESTAMPTZ, last_synced_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE (institution_id,name,source_url)
);
CREATE TABLE source_sync_logs (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), source_id UUID NOT NULL REFERENCES sources(id) ON DELETE RESTRICT,
 started_at TIMESTAMPTZ NOT NULL DEFAULT now(), completed_at TIMESTAMPTZ,
 status VARCHAR(20) NOT NULL CHECK (status IN ('running','success','partial','failed')),
 items_discovered INTEGER NOT NULL DEFAULT 0 CHECK (items_discovered >= 0),
 items_new INTEGER NOT NULL DEFAULT 0 CHECK (items_new >= 0), error_code VARCHAR(100), error_message TEXT,
 metadata JSONB NOT NULL DEFAULT '{}'
);
CREATE TABLE content_items (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), source_id UUID NOT NULL REFERENCES sources(id) ON DELETE RESTRICT,
 external_id VARCHAR(255), canonical_url TEXT NOT NULL, title TEXT NOT NULL, description TEXT,
 content_type VARCHAR(50) NOT NULL CHECK (content_type IN ('committee_transcript','institutional_outlook','high_conviction_views','asset_class_positioning','research_report','market_commentary','other')),
 content_format VARCHAR(30) NOT NULL CHECK (content_format IN ('video','audio','pdf','html','text','other')),
 published_at TIMESTAMPTZ, event_date DATE, authors_or_participants JSONB NOT NULL DEFAULT '[]',
 duration_seconds INTEGER CHECK (duration_seconds IS NULL OR duration_seconds >= 0), language VARCHAR(10),
 content_hash CHAR(64),
 ingestion_status VARCHAR(30) NOT NULL DEFAULT 'captured' CHECK (ingestion_status IN ('discovered','captured','transcription_pending','transcribed','processing','processed','failed')),
 review_status VARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (review_status IN ('pending','pending_review','approved','rejected','changes_requested','published')),
 relevance_status VARCHAR(20) NOT NULL DEFAULT 'unclassified' CHECK (relevance_status IN ('unclassified','relevant','irrelevant','uncertain')),
 metadata JSONB NOT NULL DEFAULT '{}', created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE (source_id,external_id)
);
CREATE UNIQUE INDEX uq_content_source_hash ON content_items(source_id,content_hash) WHERE content_hash IS NOT NULL;
CREATE INDEX ix_content_published_at ON content_items(published_at DESC);
CREATE INDEX ix_content_status ON content_items(ingestion_status,review_status);
CREATE TABLE original_assets (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), content_item_id UUID NOT NULL REFERENCES content_items(id) ON DELETE RESTRICT,
 asset_type VARCHAR(30) NOT NULL CHECK (asset_type IN ('original_video','original_audio','pdf','html_snapshot','transcript_file','other')),
 storage_uri TEXT, source_url TEXT, mime_type VARCHAR(150), language VARCHAR(10), content_hash CHAR(64),
 captured_at TIMESTAMPTZ NOT NULL DEFAULT now(), rights_or_access_notes TEXT, metadata JSONB NOT NULL DEFAULT '{}',
 CHECK (storage_uri IS NOT NULL OR source_url IS NOT NULL)
);
CREATE TABLE transcripts (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), content_item_id UUID NOT NULL REFERENCES content_items(id) ON DELETE RESTRICT,
 version INTEGER NOT NULL CHECK (version > 0), full_text TEXT, storage_uri TEXT, extraction_method VARCHAR(80) NOT NULL,
 language VARCHAR(10), status VARCHAR(20) NOT NULL CHECK (status IN ('completed','partial','failed')),
 quality_score NUMERIC(5,4) CHECK (quality_score IS NULL OR quality_score BETWEEN 0 AND 1), quality_notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE (content_item_id,version),
 CHECK (full_text IS NOT NULL OR storage_uri IS NOT NULL)
);
CREATE TABLE content_segments (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), transcript_id UUID NOT NULL REFERENCES transcripts(id) ON DELETE RESTRICT,
 segment_index INTEGER NOT NULL CHECK (segment_index >= 0), text TEXT NOT NULL, speaker VARCHAR(200),
 start_timestamp_seconds NUMERIC(12,3), end_timestamp_seconds NUMERIC(12,3),
 page_number INTEGER CHECK (page_number IS NULL OR page_number > 0), section_reference VARCHAR(500),
 metadata JSONB NOT NULL DEFAULT '{}', UNIQUE (transcript_id,segment_index),
 CHECK (start_timestamp_seconds IS NULL OR start_timestamp_seconds >= 0),
 CHECK (end_timestamp_seconds IS NULL OR end_timestamp_seconds >= 0),
 CHECK (start_timestamp_seconds IS NULL OR end_timestamp_seconds IS NULL OR end_timestamp_seconds >= start_timestamp_seconds)
);
CREATE TABLE analysis_runs (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), content_item_id UUID NOT NULL REFERENCES content_items(id) ON DELETE RESTRICT,
 transcript_id UUID REFERENCES transcripts(id) ON DELETE RESTRICT, model_provider VARCHAR(80) NOT NULL,
 model_name VARCHAR(120) NOT NULL, prompt_version VARCHAR(80) NOT NULL, schema_version VARCHAR(30) NOT NULL DEFAULT '1.0',
 parameters_json JSONB NOT NULL DEFAULT '{}',
 status VARCHAR(20) NOT NULL CHECK (status IN ('queued','running','completed','partial','failed','invalid_output')),
 raw_output JSONB, structured_output JSONB, error_message TEXT, started_at TIMESTAMPTZ, completed_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 CHECK (completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at)
);
CREATE INDEX ix_analysis_content_created ON analysis_runs(content_item_id,created_at DESC);
CREATE INDEX ix_analysis_status ON analysis_runs(status);
CREATE TABLE investment_views (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), analysis_run_id UUID NOT NULL REFERENCES analysis_runs(id) ON DELETE RESTRICT,
 topic VARCHAR(120) NOT NULL, region VARCHAR(80), asset_class VARCHAR(80), asset_subclass VARCHAR(100),
 instrument_or_market VARCHAR(200),
 epistemic_type VARCHAR(40) NOT NULL CHECK (epistemic_type IN ('FACT_OR_OBSERVATION','MARKET_EXPECTATION','INDIVIDUAL_OPINION','COMMITTEE_CONSENSUS','FORMAL_DECISION','RECOMMENDATION','SYSTEM_INFERENCE')),
 direction VARCHAR(20) NOT NULL CHECK (direction IN ('very_negative','negative','neutral','positive','very_positive','not_available')),
 conviction VARCHAR(20) NOT NULL CHECK (conviction IN ('low','moderate','high','not_available')),
 horizon VARCHAR(20) NOT NULL CHECK (horizon IN ('short_term','medium_term','long_term','not_available')),
 original_expression TEXT, normalized_statement TEXT NOT NULL,
 direction_provenance JSONB NOT NULL, conviction_provenance JSONB NOT NULL, horizon_provenance JSONB NOT NULL,
 extraction_confidence NUMERIC(5,4) NOT NULL CHECK (extraction_confidence BETWEEN 0 AND 1),
 attribution VARCHAR(300), created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_views_topic_region ON investment_views(topic,region);
CREATE INDEX ix_views_asset ON investment_views(asset_class,asset_subclass);
CREATE INDEX ix_views_direction ON investment_views(direction,conviction,horizon);
CREATE TABLE evidences (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), investment_view_id UUID REFERENCES investment_views(id) ON DELETE RESTRICT,
 analysis_run_id UUID NOT NULL REFERENCES analysis_runs(id) ON DELETE RESTRICT,
 segment_id UUID REFERENCES content_segments(id) ON DELETE RESTRICT, quote TEXT NOT NULL,
 page_number INTEGER CHECK (page_number IS NULL OR page_number > 0), section_reference VARCHAR(500),
 timestamp_start_seconds NUMERIC(12,3), timestamp_end_seconds NUMERIC(12,3), source_url TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 CHECK (timestamp_start_seconds IS NULL OR timestamp_start_seconds >= 0),
 CHECK (timestamp_end_seconds IS NULL OR timestamp_end_seconds >= 0),
 CHECK (timestamp_start_seconds IS NULL OR timestamp_end_seconds IS NULL OR timestamp_end_seconds >= timestamp_start_seconds)
);
CREATE INDEX ix_evidence_view ON evidences(investment_view_id);
CREATE TABLE risks_opportunities (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), analysis_run_id UUID NOT NULL REFERENCES analysis_runs(id) ON DELETE RESTRICT,
 item_type VARCHAR(15) NOT NULL CHECK (item_type IN ('risk','opportunity')), title VARCHAR(300) NOT NULL,
 description TEXT NOT NULL, region VARCHAR(80),
 horizon VARCHAR(20) NOT NULL CHECK (horizon IN ('short_term','medium_term','long_term','not_available')),
 probability NUMERIC(5,4) CHECK (probability IS NULL OR probability BETWEEN 0 AND 1),
 impact VARCHAR(20) NOT NULL CHECK (impact IN ('low','moderate','high','not_available')),
 epistemic_type VARCHAR(40) NOT NULL CHECK (epistemic_type IN ('FACT_OR_OBSERVATION','MARKET_EXPECTATION','INDIVIDUAL_OPINION','COMMITTEE_CONSENSUS','FORMAL_DECISION','RECOMMENDATION','SYSTEM_INFERENCE')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE scenarios (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), analysis_run_id UUID NOT NULL REFERENCES analysis_runs(id) ON DELETE RESTRICT,
 scenario_type VARCHAR(20) NOT NULL CHECK (scenario_type IN ('base','upside','downside','tail','other')),
 description TEXT NOT NULL, assumptions JSONB NOT NULL DEFAULT '[]', triggers JSONB NOT NULL DEFAULT '[]',
 probability NUMERIC(5,4) CHECK (probability IS NULL OR probability BETWEEN 0 AND 1),
 horizon VARCHAR(20) NOT NULL CHECK (horizon IN ('short_term','medium_term','long_term','not_available')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE risk_opportunity_evidences (
 risk_opportunity_id UUID NOT NULL REFERENCES risks_opportunities(id) ON DELETE RESTRICT,
 evidence_id UUID NOT NULL REFERENCES evidences(id) ON DELETE RESTRICT,
 PRIMARY KEY (risk_opportunity_id, evidence_id)
);
CREATE TABLE scenario_evidences (
 scenario_id UUID NOT NULL REFERENCES scenarios(id) ON DELETE RESTRICT,
 evidence_id UUID NOT NULL REFERENCES evidences(id) ON DELETE RESTRICT,
 PRIMARY KEY (scenario_id, evidence_id)
);
CREATE TABLE indicator_mentions (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 analysis_run_id UUID NOT NULL REFERENCES analysis_runs(id) ON DELETE RESTRICT,
 indicator_name VARCHAR(200) NOT NULL,
 region VARCHAR(80),
 reason_to_monitor TEXT NOT NULL,
 trigger_or_threshold TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE indicator_mention_evidences (
 indicator_mention_id UUID NOT NULL REFERENCES indicator_mentions(id) ON DELETE RESTRICT,
 evidence_id UUID NOT NULL REFERENCES evidences(id) ON DELETE RESTRICT,
 PRIMARY KEY (indicator_mention_id, evidence_id)
);
CREATE TABLE indicators (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), canonical_name VARCHAR(200) NOT NULL UNIQUE,
 category VARCHAR(80), default_unit VARCHAR(50), description TEXT
);
CREATE TABLE indicator_observations (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), indicator_id UUID NOT NULL REFERENCES indicators(id) ON DELETE RESTRICT,
 source_name VARCHAR(150) NOT NULL, region VARCHAR(80), observation_date DATE NOT NULL, published_at TIMESTAMPTZ,
 value NUMERIC(24,8) NOT NULL, unit VARCHAR(50), frequency VARCHAR(30), methodology TEXT, source_url TEXT,
 captured_at TIMESTAMPTZ NOT NULL DEFAULT now(), metadata JSONB NOT NULL DEFAULT '{}',
 UNIQUE (indicator_id,source_name,region,observation_date)
);
CREATE INDEX ix_indicator_obs_date ON indicator_observations(indicator_id,observation_date DESC);
CREATE TABLE view_series (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
 view_key CHAR(64) NOT NULL,
 topic VARCHAR(120) NOT NULL,
 region VARCHAR(80),
 asset_class VARCHAR(80),
 asset_subclass VARCHAR(100),
 instrument_or_market VARCHAR(200),
 epistemic_type VARCHAR(40) NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE (institution_id, view_key)
);
CREATE INDEX ix_view_series_dimensions ON view_series(topic, region, asset_class, asset_subclass);

CREATE TABLE view_snapshots (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 series_id UUID NOT NULL REFERENCES view_series(id) ON DELETE RESTRICT,
 investment_view_id UUID NOT NULL REFERENCES investment_views(id) ON DELETE RESTRICT,
 snapshot_at TIMESTAMPTZ NOT NULL DEFAULT now(), source_published_at TIMESTAMPTZ,
 direction VARCHAR(20) NOT NULL, conviction VARCHAR(20) NOT NULL, horizon VARCHAR(20) NOT NULL,
 normalized_statement TEXT NOT NULL, evidence_ids UUID[] NOT NULL DEFAULT '{}', snapshot_hash CHAR(64) NOT NULL,
 UNIQUE (investment_view_id,snapshot_hash)
);
CREATE INDEX ix_snapshots_view_date ON view_snapshots(investment_view_id,snapshot_at DESC);
CREATE TABLE view_changes (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), previous_snapshot_id UUID NOT NULL REFERENCES view_snapshots(id) ON DELETE RESTRICT,
 current_snapshot_id UUID NOT NULL REFERENCES view_snapshots(id) ON DELETE RESTRICT,
 change_type VARCHAR(30) NOT NULL CHECK (change_type IN ('new_view','direction_change','conviction_change','horizon_change','rationale_change','reversal','no_material_change')),
 change_status VARCHAR(20) NOT NULL CHECK (change_status IN ('explicit','normalized','inferred','uncertain')),
 description TEXT NOT NULL, comparability_notes TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE (previous_snapshot_id,current_snapshot_id,change_type), CHECK (previous_snapshot_id <> current_snapshot_id)
);
CREATE TABLE cross_institutional_comparisons (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), topic VARCHAR(120) NOT NULL, region VARCHAR(80), asset_class VARCHAR(80),
 horizon VARCHAR(20), comparison_period_start DATE, comparison_period_end DATE, comparison_method VARCHAR(80) NOT NULL,
 result JSONB NOT NULL, coverage_count INTEGER NOT NULL DEFAULT 0 CHECK (coverage_count >= 0),
 caveats JSONB NOT NULL DEFAULT '[]', created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE comparison_views (
 comparison_id UUID NOT NULL REFERENCES cross_institutional_comparisons(id) ON DELETE RESTRICT,
 investment_view_id UUID NOT NULL REFERENCES investment_views(id) ON DELETE RESTRICT,
 PRIMARY KEY (comparison_id,investment_view_id)
);
CREATE TABLE users (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), email VARCHAR(320) NOT NULL UNIQUE,
 display_name VARCHAR(200) NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE roles (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), name VARCHAR(40) NOT NULL UNIQUE
 CHECK (name IN ('administrator','reviewer','committee_member'))
);
CREATE TABLE user_roles (
 user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
 role_id UUID NOT NULL REFERENCES roles(id) ON DELETE RESTRICT, PRIMARY KEY (user_id,role_id)
);
CREATE TABLE reviews (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), content_item_id UUID NOT NULL REFERENCES content_items(id) ON DELETE RESTRICT,
 analysis_run_id UUID NOT NULL REFERENCES analysis_runs(id) ON DELETE RESTRICT,
 reviewer_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
 status VARCHAR(25) NOT NULL CHECK (status IN ('approved','rejected','changes_requested')),
 comments TEXT, reviewed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_reviews_analysis ON reviews(analysis_run_id,reviewed_at DESC);
CREATE TABLE reports (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 report_type VARCHAR(40) NOT NULL CHECK (report_type IN ('source_report','comparative_intelligence','consolidated_outlook')),
 title VARCHAR(300) NOT NULL, period_start DATE, period_end DATE, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE report_versions (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), report_id UUID NOT NULL REFERENCES reports(id) ON DELETE RESTRICT,
 version_number INTEGER NOT NULL CHECK (version_number > 0),
 status VARCHAR(20) NOT NULL CHECK (status IN ('draft','pending_review','approved','published','superseded')),
 content JSONB NOT NULL, source_analysis_run_ids UUID[] NOT NULL DEFAULT '{}', cutoff_at TIMESTAMPTZ NOT NULL,
 created_by UUID REFERENCES users(id) ON DELETE RESTRICT, approved_by UUID REFERENCES users(id) ON DELETE RESTRICT,
 approved_at TIMESTAMPTZ, published_at TIMESTAMPTZ, correction_reason TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE (report_id,version_number),
 CHECK (status <> 'published' OR (approved_by IS NOT NULL AND approved_at IS NOT NULL))
);
CREATE TABLE audit_events (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), actor_user_id UUID REFERENCES users(id) ON DELETE RESTRICT,
 action VARCHAR(100) NOT NULL, entity_type VARCHAR(80) NOT NULL, entity_id UUID,
 occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(), details JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX ix_audit_entity ON audit_events(entity_type,entity_id,occurred_at DESC);
INSERT INTO roles(name) VALUES ('administrator'),('reviewer'),('committee_member') ON CONFLICT (name) DO NOTHING;
COMMIT;
