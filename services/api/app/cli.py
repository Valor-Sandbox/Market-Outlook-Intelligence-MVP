"""Operator CLI (no HTTP user administration exists before Phase 4).

    python -m app.cli create-user --email ana@example.com --name "Ana" --role administrator
    python -m app.cli issue-token --email ana@example.com --name laptop
    python -m app.cli revoke-token --email ana@example.com --name laptop

The plaintext token is printed once and never stored.
"""

import argparse
import sys
from datetime import UTC, datetime

from sqlalchemy import select

from app.db.session import get_sessionmaker
from app.models.enums import ROLE_NAMES
from app.models.governance import ApiToken, User
from app.services import audit
from app.services.users import create_user, issue_token


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    cu = sub.add_parser("create-user", help="Create a user with roles and print a first API token")
    cu.add_argument("--email", required=True)
    cu.add_argument("--name", required=True)
    cu.add_argument("--role", action="append", choices=ROLE_NAMES, required=True)

    it = sub.add_parser("issue-token", help="Issue an additional API token")
    it.add_argument("--email", required=True)
    it.add_argument("--name", required=True)

    rt = sub.add_parser("revoke-token", help="Revoke a user's token(s) by name")
    rt.add_argument("--email", required=True)
    rt.add_argument("--name", required=True)

    args = parser.parse_args(argv)
    with get_sessionmaker()() as db:
        if args.command == "create-user":
            user = create_user(db, email=args.email, display_name=args.name, roles=args.role)
            token = issue_token(db, user=user, name="initial")
            db.commit()
            print(f"user {user.email} created with roles {sorted(args.role)}")
            print(f"API token (shown once): {token}")
            return 0
        user_obj = db.scalars(select(User).where(User.email == args.email.strip().lower())).one_or_none()
        if user_obj is None:
            print("user not found", file=sys.stderr)
            return 1
        if args.command == "issue-token":
            token = issue_token(db, user=user_obj, name=args.name)
            db.commit()
            print(f"API token (shown once): {token}")
            return 0
        tokens = db.scalars(
            select(ApiToken).where(
                ApiToken.user_id == user_obj.id, ApiToken.name == args.name, ApiToken.revoked_at.is_(None)
            )
        ).all()
        for t in tokens:
            t.revoked_at = datetime.now(UTC)
            audit.record(
                db, actor_id=None, action="api_token.revoked", entity_type="api_token", entity_id=t.id
            )
        db.commit()
        print(f"revoked {len(tokens)} token(s)")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
