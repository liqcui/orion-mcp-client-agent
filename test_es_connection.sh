#!/bin/bash

##############################################################################
# OpenSearch/Elasticsearch Data Discovery Script
#
# Purpose: Find what performance data actually exists in your ES cluster
# and test if it can be queried correctly
##############################################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
ES_SERVER="${ES_SERVER:-http://localhost:9200}"
INDICES_PATTERN="perf_scale_ci-*"

echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   OpenSearch Data Discovery for Orion MCP                 ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

##############################################################################
# Test 1: Cluster Health
##############################################################################
echo -e "${YELLOW}[Test 1]${NC} Checking cluster health..."
HEALTH=$(curl -sk "$ES_SERVER/_cluster/health" | jq -r '.status')
if [ "$HEALTH" = "green" ] || [ "$HEALTH" = "yellow" ]; then
    echo -e "  ${GREEN}✓${NC} Cluster is ${HEALTH}"
else
    echo -e "  ${RED}✗${NC} Cluster is ${HEALTH}"
    exit 1
fi
echo ""

##############################################################################
# Test 2: List Performance Indices
##############################################################################
echo -e "${YELLOW}[Test 2]${NC} Listing performance indices..."
curl -sk "$ES_SERVER/_cat/indices/${INDICES_PATTERN}?v&h=index,docs.count,store.size&s=index:desc" | head -10
echo ""

##############################################################################
# Test 3: Find Available Versions
##############################################################################
echo -e "${YELLOW}[Test 3]${NC} Finding available OpenShift versions..."
VERSIONS=$(curl -sk -X POST "$ES_SERVER/${INDICES_PATTERN}/_search" \
  -H 'Content-Type: application/json' \
  -d '{
    "size": 0,
    "aggs": {
      "versions": {
        "terms": {
          "field": "version.keyword",
          "size": 50
        }
      }
    }
  }' | jq -r '.aggregations.versions.buckets[] | "  \(.key) (\(.doc_count) documents)"')

if [ -n "$VERSIONS" ]; then
    echo -e "${GREEN}Found versions:${NC}"
    echo "$VERSIONS"
else
    echo -e "${RED}No versions found or field name is different${NC}"

    # Try alternative field names
    echo ""
    echo -e "${YELLOW}Trying alternative field names...${NC}"

    # Get a sample document to see the structure
    SAMPLE=$(curl -sk -X POST "$ES_SERVER/${INDICES_PATTERN}/_search" \
      -H 'Content-Type: application/json' \
      -d '{"size": 1}' | jq -r '.hits.hits[0]._source')

    echo -e "${BLUE}Sample document structure:${NC}"
    echo "$SAMPLE" | jq 'keys'
fi
echo ""

##############################################################################
# Test 4: Find Available Configurations/Benchmarks
##############################################################################
echo -e "${YELLOW}[Test 4]${NC} Finding available configurations/benchmarks..."

# Try different possible field names
for FIELD in "benchmark.keyword" "config.keyword" "workload.keyword" "scenario.keyword"; do
    CONFIGS=$(curl -sk -X POST "$ES_SERVER/${INDICES_PATTERN}/_search" \
      -H 'Content-Type: application/json' \
      -d "{
        \"size\": 0,
        \"aggs\": {
          \"configs\": {
            \"terms\": {
              \"field\": \"$FIELD\",
              \"size\": 50
            }
          }
        }
      }" 2>/dev/null | jq -r '.aggregations.configs.buckets[]? | "  \(.key) (\(.doc_count) documents)"')

    if [ -n "$CONFIGS" ]; then
        echo -e "${GREEN}Found configurations (field: $FIELD):${NC}"
        echo "$CONFIGS"
        BENCHMARK_FIELD="$FIELD"
        break
    fi
done

if [ -z "$CONFIGS" ]; then
    echo -e "${RED}No configurations found. Checking document structure...${NC}"
fi
echo ""

##############################################################################
# Test 5: Sample Document Analysis
##############################################################################
echo -e "${YELLOW}[Test 5]${NC} Analyzing sample document structure..."

SAMPLE_DOC=$(curl -sk -X POST "$ES_SERVER/${INDICES_PATTERN}/_search" \
  -H 'Content-Type: application/json' \
  -d '{
    "size": 1,
    "query": {
      "range": {
        "timestamp": {"gte": "now-30d"}
      }
    }
  }' | jq '.hits.hits[0]._source')

if [ "$SAMPLE_DOC" != "null" ] && [ -n "$SAMPLE_DOC" ]; then
    echo -e "${GREEN}Sample document found:${NC}"
    echo "$SAMPLE_DOC" | jq '{
      version: .version,
      benchmark: .benchmark,
      config: .config,
      workload: .workload,
      uuid: .uuid,
      timestamp: .timestamp
    }'

    echo ""
    echo -e "${BLUE}All top-level fields:${NC}"
    echo "$SAMPLE_DOC" | jq -r 'keys[]' | sort
else
    echo -e "${RED}No documents found in the last 30 days${NC}"
fi
echo ""

##############################################################################
# Test 6: Query Recent Data
##############################################################################
echo -e "${YELLOW}[Test 6]${NC} Querying recent data (last 7 days)..."

RECENT_COUNT=$(curl -sk -X POST "$ES_SERVER/${INDICES_PATTERN}/_search" \
  -H 'Content-Type: application/json' \
  -d '{
    "size": 0,
    "query": {
      "range": {
        "timestamp": {"gte": "now-7d"}
      }
    }
  }' | jq -r '.hits.total.value // .hits.total')

echo -e "  Found ${GREEN}${RECENT_COUNT}${NC} documents in the last 7 days"
echo ""

##############################################################################
# Test 7: Test Specific Version Query
##############################################################################
echo -e "${YELLOW}[Test 7]${NC} Testing version-specific queries..."

# Get the first available version from Test 3
TEST_VERSION=$(curl -sk -X POST "$ES_SERVER/${INDICES_PATTERN}/_search" \
  -H 'Content-Type: application/json' \
  -d '{
    "size": 0,
    "aggs": {
      "versions": {
        "terms": {
          "field": "version.keyword",
          "size": 1
        }
      }
    }
  }' | jq -r '.aggregations.versions.buckets[0].key')

if [ -n "$TEST_VERSION" ] && [ "$TEST_VERSION" != "null" ]; then
    echo -e "  Testing with version: ${BLUE}${TEST_VERSION}${NC}"

    VERSION_DATA=$(curl -sk -X POST "$ES_SERVER/${INDICES_PATTERN}/_search" \
      -H 'Content-Type: application/json' \
      -d "{
        \"size\": 1,
        \"query\": {
          \"term\": {
            \"version.keyword\": \"$TEST_VERSION\"
          }
        }
      }" | jq '.hits.hits[0]._source')

    if [ "$VERSION_DATA" != "null" ] && [ -n "$VERSION_DATA" ]; then
        echo -e "  ${GREEN}✓${NC} Successfully queried version ${TEST_VERSION}"
        echo ""
        echo -e "${BLUE}Sample data for version ${TEST_VERSION}:${NC}"
        echo "$VERSION_DATA" | jq '{
          version,
          benchmark,
          uuid,
          timestamp,
          metadata: .metadata // .meta // "N/A"
        }'
    else
        echo -e "  ${RED}✗${NC} Failed to query version ${TEST_VERSION}"
    fi
else
    echo -e "  ${RED}✗${NC} No versions available to test"
fi
echo ""

##############################################################################
# Test 8: Field Mapping Analysis
##############################################################################
echo -e "${YELLOW}[Test 8]${NC} Analyzing index field mappings..."

LATEST_INDEX=$(curl -sk "$ES_SERVER/_cat/indices/${INDICES_PATTERN}?h=index&s=index:desc" | head -1)

if [ -n "$LATEST_INDEX" ]; then
    echo -e "  Analyzing index: ${BLUE}${LATEST_INDEX}${NC}"

    MAPPING=$(curl -sk "$ES_SERVER/${LATEST_INDEX}/_mapping" | jq -r '.[].mappings.properties | keys[]' | sort)

    echo -e "${BLUE}Available fields:${NC}"
    echo "$MAPPING" | grep -E "version|benchmark|config|workload|metric|uuid|timestamp" | sed 's/^/  /'
fi
echo ""

##############################################################################
# Test 9: Generate Sample Query for Orion
##############################################################################
echo -e "${YELLOW}[Test 9]${NC} Generating sample query for Orion..."

# Get actual values from the data
SAMPLE_VERSION=$(curl -sk -X POST "$ES_SERVER/${INDICES_PATTERN}/_search" \
  -H 'Content-Type: application/json' \
  -d '{"size": 1, "query": {"range": {"timestamp": {"gte": "now-30d"}}}}' \
  | jq -r '.hits.hits[0]._source.version // "4.20"')

SAMPLE_BENCHMARK=$(curl -sk -X POST "$ES_SERVER/${INDICES_PATTERN}/_search" \
  -H 'Content-Type: application/json' \
  -d '{"size": 1, "query": {"range": {"timestamp": {"gte": "now-30d"}}}}' \
  | jq -r '.hits.hits[0]._source.benchmark // .hits.hits[0]._source.config // "cluster-density-v2"')

cat << EOF
${GREEN}Sample Orion MCP Query:${NC}

curl -X POST http://localhost:8082/api/tools/openshift_report_on \\
  -H "Content-Type: application/json" \\
  -d '{
    "versions": "${SAMPLE_VERSION}",
    "lookback": "30",
    "config": "${SAMPLE_BENCHMARK}"
  }'

${GREEN}Sample Chat UI Query:${NC}

"Show me performance data for OpenShift version ${SAMPLE_VERSION} using the ${SAMPLE_BENCHMARK} configuration from the last 30 days."

EOF

##############################################################################
# Test 10: Summary & Recommendations
##############################################################################
echo -e "${YELLOW}[Test 10]${NC} Summary & Recommendations"
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"

# Check if we found usable data
if [ -n "$VERSIONS" ] && [ -n "$CONFIGS" ]; then
    echo -e "${GREEN}✓ Data is available in OpenSearch${NC}"
    echo ""
    echo -e "${BLUE}Working Configuration:${NC}"
    echo -e "  ES_SERVER: ${ES_SERVER}"
    echo -e "  Indices: ${INDICES_PATTERN}"
    echo -e "  Version field: version.keyword"
    echo -e "  Config field: ${BENCHMARK_FIELD}"
    echo ""
    echo -e "${GREEN}Recommendation:${NC}"
    echo -e "  1. Verify Orion MCP server is using ES_SERVER=${ES_SERVER}"
    echo -e "  2. Ensure Orion library is configured to query ${INDICES_PATTERN}"
    echo -e "  3. Use one of the versions found above in your queries"
    echo -e "  4. Restart Orion MCP server if configuration changed"
elif [ -n "$SAMPLE_DOC" ]; then
    echo -e "${YELLOW}⚠ Data exists but field names may be different${NC}"
    echo ""
    echo -e "${BLUE}Action Required:${NC}"
    echo -e "  1. Check the 'Sample document structure' in Test 5 above"
    echo -e "  2. Update Orion library configuration to use correct field names"
    echo -e "  3. Common field variations:"
    echo -e "     - version vs ocpVersion vs cluster_version"
    echo -e "     - benchmark vs config vs workload vs scenario"
else
    echo -e "${RED}✗ No data found in the last 30 days${NC}"
    echo ""
    echo -e "${BLUE}Action Required:${NC}"
    echo -e "  1. Verify indices contain data: ${INDICES_PATTERN}"
    echo -e "  2. Check if data is older than 30 days"
    echo -e "  3. Verify correct ES_SERVER is set"
    echo -e "  4. Check if authentication is required"
fi

echo ""
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}Test complete!${NC}"
echo ""
