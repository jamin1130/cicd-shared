#!/usr/bin/env bash
# Governance settings for the public cicd-shared repo (G01, G02, G03, G07, C13).
#
# Dry-run by default; `--apply` performs the calls. Run this LAST: once the ruleset
# is active, every change to main has to go through a pull request.
#
#   governance/apply-shared.sh                 # print the plan
#   governance/apply-shared.sh --apply         # ruleset with no bypass (demonstration state)
#   governance/apply-shared.sh --apply --admin-bypass  # final state: owner can hotfix
#
# Sources of truth:
#   .github/rulesets/main.json    branch ruleset, required check `gate`
#   .github/environments/release.json  reviewers, branch policy main
set -euo pipefail

APPLY=false
ADMIN_BYPASS=false
REPO=jamin1130/cicd-shared
failures=0

usage() { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }

while [ $# -gt 0 ]; do
  case $1 in
    --apply) APPLY=true; shift ;;
    --admin-bypass) ADMIN_BYPASS=true; shift ;;
    --repo) REPO=${2:?}; shift 2 ;;
    -h|--help) usage ;;
    *) echo "unknown argument: $1" >&2; usage ;;
  esac
done

say() { printf '%s\n' "$*"; }

call() { # METHOD PATH [BODY] -> prints; executes with --apply
  local method=$1 path=$2 body=${3:-}
  local url="repos/$REPO${path:+/$path}"
  local out rc
  if ! $APPLY; then
    printf 'DRY-RUN  gh api -X %s %s' "$method" "$url"
    [ -n "$body" ] && printf ' --input - <<< %q' "$body"
    printf '\n'
    return 0
  fi
  printf 'APPLY    %s %s\n' "$method" "$url"
  set +e
  if [ -n "$body" ]; then
    out=$(printf '%s' "$body" | gh api -X "$method" "$url" --input - 2>&1)
  else
    out=$(gh api -X "$method" "$url" 2>&1)
  fi
  rc=$?
  set -e
  if [ $rc -ne 0 ]; then
    failures=$((failures + 1))
    say "ERROR    $out" >&2
  fi
}

say "repo: $REPO   apply: $APPLY   admin-bypass: $ADMIN_BYPASS"

say '--- repository toggles for auto-merge'
call PATCH '' '{"allow_auto_merge":true,"delete_branch_on_merge":true,"allow_update_branch":true}'

say '--- Pages: GitHub Actions as the build source'
if $APPLY && gh api "repos/$REPO/pages" >/dev/null 2>&1; then
  say 'SKIP     Pages already enabled'
else
  call POST pages '{"build_type":"workflow"}'
fi

say '--- environment release: required reviewer, branch policy main'
reviewer=$(gh api user --jq .id)
body=$(printf '%s' "$(cat .github/environments/release.json)" | \
  python3 -c 'import json,sys; d=json.load(sys.stdin); d.pop("_comment",None); d.pop("name",None); d["reviewers"]=[{"type":"User","id":int(sys.argv[1])}]; d["can_admins_bypass"]=False; print(json.dumps(d))' "$reviewer")
call PUT environments/release "$body"
if $APPLY && gh api "repos/$REPO/environments/release/deployment-branch-policies" \
    --jq '.branch_policies[].name' 2>/dev/null | grep -qx main; then
  say 'SKIP     branch policy main already present'
else
  call POST environments/release/deployment-branch-policies '{"name":"main","type":"branch"}'
fi

say '--- branch ruleset: PR, required check gate, no force push, no deletion'
ruleset=$(cat .github/rulesets/main.json)
if $ADMIN_BYPASS; then
  ruleset=$(printf '%s' "$ruleset" | jq '.bypass_actors = [{"actor_id":5,"actor_type":"RepositoryRole","bypass_mode":"always"}]')
fi
existing=$(gh api "repos/$REPO/rulesets" --jq '.[] | select(.name=="main-protection") | .id' 2>/dev/null || true)
if [ -n "$existing" ]; then
  call PUT "rulesets/$existing" "$ruleset"
else
  call POST rulesets "$ruleset"
fi

say "done: $failures error(s)"
[ "$failures" -eq 0 ]
