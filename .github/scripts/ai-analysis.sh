#!/usr/bin/env bash
# Analyzes the initial message of an issue or PR with GitHub Models,
# then posts or updates in place the comment headed "AI Analysis".
# The report comes from the event payload file (GITHUB_EVENT_PATH),
# never interpolated into the workflow: event data interpolated into
# a run script is the template injection that zizmor flags.
# Style constraint: no quoted string spans lines, and every
# bracket, brace and parenthesis closes on the line where it opens:
# beautysh, the shell formatter several host repositories run, does
# not track quotes across lines and rejects such a script with an
# indent/outdent mismatch.
set -euo pipefail

EVENT="${GITHUB_EVENT_PATH:?the event payload file is required}"
API="https://api.github.com/repos/${GITHUB_REPOSITORY:?}"
ENDPOINT="https://models.github.ai/inference/chat/completions"
MARKER="AI Analysis"

NUMBER=$(jq -r '.issue.number // .pull_request.number' "${EVENT}")
TITLE=$(jq -r '.issue.title // .pull_request.title' "${EVENT}")
BODY=$(jq -r '.issue.body // .pull_request.body // ""' "${EVENT}")

SYSTEM=$(printf '%s\n' \
        'You analyze a bug report, feature request or pull request' \
        'description against this reporting contract:' \
        '- telegraphic: short sentences, technical facts only, no pleasantries' \
        '- minimal reproduction first: exact commands, exact versions, observed' \
        '  vs expected, each in code blocks' \
        '- a proposed solution is expected and must pin the exact lines of the' \
        '  analyzed version with permalinks (commit sha with a line fragment,' \
        '  never a branch)' \
        '- no speculation on cause or intent, no "me too", a feature request' \
        '  needs a demonstrated use case' \
        'Answer in the same telegraphic style, plain markdown, exactly two parts:' \
        '1. ONE sentence concluding whether the report is actionable as-is;' \
        '   name what is missing or violates the contract in that sentence.' \
        '2. The description of the report per the contract: symptom,' \
        '   reproduction, versions, expected, proposed solution with pinned' \
        '   permalinks, use case when relevant. State what is present and what' \
    '  is missing. Nothing else, no advice, no hedging.')

payload=$(jq -n --arg model "${MODEL}" --arg system "${SYSTEM}" --arg title "${TITLE}" --arg body "${BODY:-(no body)}" '{model: $model, messages: [{role: "system", content: $system}, {role: "user", content: ("# " + $title + "\n\n" + $body)}], temperature: 0}')

analysis=$(curl -fsSL --retry 3 --retry-all-errors -X POST "${ENDPOINT}" -H "Authorization: Bearer ${GH_TOKEN}" -H "Content-Type: application/json" -d "${payload}" | jq -r '.choices[0].message.content')

if [ -z "${analysis}" ] || [ "${analysis}" = "null" ]; then
    echo "::error::GitHub Models returned no content; check MODEL and the rate limits"
    exit 1
fi

comment=$(printf '%s\n\n%s\n' "${MARKER}" "${analysis}")

# the bot's previous analysis comment is updated, never stacked
existing=$(gh api "${API}/issues/${NUMBER}/comments?per_page=100" --jq '[.[] | select(.user.login == "github-actions[bot]" and (.body | startswith("AI Analysis")))][0].id // empty' | head -n1)

if [ -n "${existing}" ]; then
    gh api -X PATCH "${API}/issues/comments/${existing}" -f body="${comment}" >/dev/null
else
    gh api "${API}/issues/${NUMBER}/comments" -f body="${comment}" >/dev/null
fi
