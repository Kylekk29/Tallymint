#!/bin/sh
# Host-side wrapper for the Tallymint operator-only merchant account console.
set -eu
cd "$(dirname "$0")"

if [ -n "${TALLY_COMPOSE_PROJECT:-}" ]; then
  case "$TALLY_COMPOSE_PROJECT" in
    *[!a-z0-9_-]*|'') echo "Invalid TALLY_COMPOSE_PROJECT" >&2; exit 2 ;;
  esac
  PROJECT_OPT="-p $TALLY_COMPOSE_PROJECT"
else
  PROJECT_OPT=""
fi
ACTOR="${ADMIN_ACTOR:-${SUDO_USER:-${USER:-operator}}}"

# TTY is needed for the interactive prompts; piped stdin stays non-TTY for --list/--log.
if [ -t 0 ]; then
  # shellcheck disable=SC2086
  exec docker compose $PROJECT_OPT exec -e ADMIN_ACTOR="$ACTOR" app python server/admin_accounts.py "$@"
else
  # shellcheck disable=SC2086
  exec docker compose $PROJECT_OPT exec -T -e ADMIN_ACTOR="$ACTOR" app python server/admin_accounts.py "$@"
fi
