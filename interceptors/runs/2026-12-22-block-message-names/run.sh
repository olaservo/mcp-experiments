# 16 runs per arm, interleaved, 6 at a time. Needs HF_TOKEN, and goose built from the commit in the card, with rmcp and rmcp-macros at 3.9.0, on the PATH.
# BEFORE and AFTER are checkouts of olaservo/citation-audit-demo at 85e4dac and d1db306, each after npm install.
: "${BEFORE:?}" "${AFTER:?}" "${HF_TOKEN:?}"
export OUT="${OUT:-$PWD/runs}" BEFORE AFTER HF_TOKEN
mkdir -p "$OUT"
export GOOSE_PROVIDER=huggingface GOOSE_MODEL=moonshotai/Kimi-K3.1-Pro:nebius
export Q="List every unemployment figure the open data portal gives for Ireland and Northmark, each with a link to its source. Keep it short."
one(){ [ "$1" = before ] && cd "$BEFORE" || cd "$AFTER"
 timeout 100 goose run --no-session --no-profile --with-extension "portal:PORTAL_CITE_UNDECLARED=1 node --import tsx src/citations/portal-server.ts" --with-extension "citations:CITATION_AUDIT_MODE=block node --import tsx src/interceptors/interceptor-server.ts" --text "$Q" > "$OUT/$1-$2.txt" 2>&1; echo "$1-$2 exit $?"; }
export -f one
for i in $(seq -w 1 16); do echo "before $i"; echo "after $i"; done | xargs -P 6 -L 1 bash -c 'one $0 $1'
