#!/usr/bin/env bash
# setup.sh — fetches the Datadog official documentation (sparse) into docs/datadog/
# Run once after cloning this repo. Re-run to update to latest docs.
set -e

DOCS_DIR="$(dirname "$0")/docs/datadog"

echo "Setting up Datadog documentation reference..."

if [ -d "$DOCS_DIR/.git" ]; then
  echo "  docs/datadog already exists — pulling latest..."
  cd "$DOCS_DIR" && git fetch --depth=1 origin master && git reset --hard origin/master
  echo "  ✅ Updated."
  exit 0
fi

mkdir -p "$DOCS_DIR"
cd "$DOCS_DIR"

git init
git remote add origin https://github.com/DataDog/documentation.git

# Sparse checkout — only the content directories we need, no images or build assets
git config core.sparseCheckout true
cat > .git/info/sparse-checkout << 'SPARSE'
content/en/tracing/
content/en/logs/
content/en/infrastructure/
content/en/synthetics/
content/en/real_user_monitoring/
content/en/containers/
content/en/agent/
content/en/getting_started/tagging/
content/en/monitors/
content/en/dashboards/
SPARSE

echo "  Fetching docs (sparse, depth=1)..."
git fetch --depth=1 origin master
git checkout master

echo ""
echo "✅ Datadog documentation ready at docs/datadog/"
echo "   Products available: APM/Tracing, Logs, Infrastructure, Synthetics, RUM, Containers, Agent, Tagging, Monitors, Dashboards"
