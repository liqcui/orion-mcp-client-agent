#!/usr/bin/env python3
"""
OpenSearch Data Discovery and Testing Script for Orion MCP

Purpose: Find what data exists and generate working test queries
"""

import json
import os
import sys
from datetime import datetime, timedelta
import requests
from requests.packages.urllib3.exceptions import InsecureRequestWarning

# Suppress SSL warnings
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

# Configuration
ES_SERVER = os.getenv('ES_SERVER', 'http://localhost:9200')
INDICES_PATTERN = 'perf_scale_ci-*'
MCP_CLIENT_URL = 'http://localhost:8082'

# ANSI color codes
class Colors:
    BLUE = '\033[0;34m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    RED = '\033[0;31m'
    NC = '\033[0m'  # No Color

def print_header(text):
    print(f"\n{Colors.BLUE}{'='*60}{Colors.NC}")
    print(f"{Colors.BLUE}{text}{Colors.NC}")
    print(f"{Colors.BLUE}{'='*60}{Colors.NC}\n")

def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.NC}")

def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.NC}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠ {text}{Colors.NC}")

def query_es(endpoint, query=None, method='GET'):
    """Query OpenSearch/Elasticsearch"""
    url = f"{ES_SERVER}/{endpoint}"
    try:
        if method == 'POST':
            response = requests.post(url, json=query, verify=False, timeout=10)
        else:
            response = requests.get(url, verify=False, timeout=10)

        if response.status_code == 200:
            return response.json()
        else:
            print_error(f"ES query failed: {response.status_code}")
            return None
    except Exception as e:
        print_error(f"ES connection error: {e}")
        return None

def test_cluster_health():
    """Test 1: Check cluster health"""
    print_header("Test 1: Cluster Health")

    health = query_es('_cluster/health')
    if health:
        status = health.get('status', 'unknown')
        cluster_name = health.get('cluster_name', 'unknown')
        nodes = health.get('number_of_nodes', 0)

        print(f"Cluster: {cluster_name}")
        print(f"Status: {status}")
        print(f"Nodes: {nodes}")

        if status in ['green', 'yellow']:
            print_success(f"Cluster is healthy ({status})")
            return True
        else:
            print_error(f"Cluster is {status}")
            return False
    return False

def test_indices():
    """Test 2: List available indices"""
    print_header("Test 2: Available Indices")

    indices = query_es(f'_cat/indices/{INDICES_PATTERN}?format=json')
    if indices:
        print(f"Found {len(indices)} indices matching {INDICES_PATTERN}\n")

        # Sort by index name (descending) and show top 5
        sorted_indices = sorted(indices, key=lambda x: x['index'], reverse=True)[:5]

        print(f"{'Index':<40} {'Docs':>10} {'Size':>10}")
        print("-" * 62)
        for idx in sorted_indices:
            print(f"{idx['index']:<40} {idx.get('docs.count', '0'):>10} {idx.get('store.size', 'N/A'):>10}")

        return sorted_indices
    else:
        print_error(f"No indices found matching {INDICES_PATTERN}")
        return []

def test_versions():
    """Test 3: Find available versions"""
    print_header("Test 3: Available OpenShift Versions")

    query = {
        "size": 0,
        "aggs": {
            "versions": {
                "terms": {
                    "field": "version.keyword",
                    "size": 50
                }
            }
        }
    }

    result = query_es(f'{INDICES_PATTERN}/_search', query, 'POST')
    if result and 'aggregations' in result:
        buckets = result['aggregations']['versions']['buckets']

        if buckets:
            print(f"Found {len(buckets)} versions:\n")
            print(f"{'Version':<20} {'Document Count':>15}")
            print("-" * 37)
            for bucket in buckets:
                print(f"{bucket['key']:<20} {bucket['doc_count']:>15,}")
            print_success(f"Versions available: {len(buckets)}")
            return [b['key'] for b in buckets]
        else:
            print_warning("No versions found in version.keyword field")

            # Try alternative field names
            print("\nTrying alternative version field names...")
            for field in ['ocpVersion.keyword', 'ocp_version.keyword', 'cluster_version.keyword']:
                query['aggs']['versions']['terms']['field'] = field
                result = query_es(f'{INDICES_PATTERN}/_search', query, 'POST')
                if result and result.get('aggregations', {}).get('versions', {}).get('buckets'):
                    print_success(f"Found versions in field: {field}")
                    buckets = result['aggregations']['versions']['buckets']
                    return [b['key'] for b in buckets]

    return []

def test_configurations():
    """Test 4: Find available configurations"""
    print_header("Test 4: Available Configurations/Benchmarks")

    # Try different possible field names
    field_names = [
        'benchmark.keyword',
        'config.keyword',
        'workload.keyword',
        'scenario.keyword',
        'test.keyword'
    ]

    for field in field_names:
        query = {
            "size": 0,
            "aggs": {
                "configs": {
                    "terms": {
                        "field": field,
                        "size": 50
                    }
                }
            }
        }

        result = query_es(f'{INDICES_PATTERN}/_search', query, 'POST')
        if result and 'aggregations' in result:
            buckets = result['aggregations']['configs']['buckets']

            if buckets:
                print(f"\nFound configurations in field: {Colors.GREEN}{field}{Colors.NC}\n")
                print(f"{'Configuration':<50} {'Count':>10}")
                print("-" * 62)
                for bucket in buckets[:10]:  # Show top 10
                    print(f"{bucket['key']:<50} {bucket['doc_count']:>10,}")

                print_success(f"Found {len(buckets)} configurations")
                return field, [b['key'] for b in buckets]

    print_warning("No configurations found in standard fields")
    return None, []

def test_sample_document():
    """Test 5: Analyze sample document structure"""
    print_header("Test 5: Sample Document Structure")

    query = {
        "size": 1,
        "query": {
            "range": {
                "timestamp": {
                    "gte": "now-30d"
                }
            }
        }
    }

    result = query_es(f'{INDICES_PATTERN}/_search', query, 'POST')
    if result and result.get('hits', {}).get('hits'):
        doc = result['hits']['hits'][0]['_source']

        print("Sample document fields:\n")
        print(json.dumps({
            "version": doc.get('version'),
            "benchmark": doc.get('benchmark'),
            "config": doc.get('config'),
            "workload": doc.get('workload'),
            "uuid": doc.get('uuid'),
            "timestamp": doc.get('timestamp'),
        }, indent=2))

        print("\n\nAll top-level fields:")
        fields = sorted(doc.keys())
        for i in range(0, len(fields), 4):
            print("  " + "  ".join(f"{f:<20}" for f in fields[i:i+4]))

        return doc
    else:
        print_error("No documents found in the last 30 days")
        return None

def test_version_query(version):
    """Test 6: Test querying specific version"""
    print_header(f"Test 6: Query Specific Version ({version})")

    query = {
        "size": 1,
        "query": {
            "bool": {
                "must": [
                    {"term": {"version.keyword": version}},
                    {"range": {"timestamp": {"gte": "now-30d"}}}
                ]
            }
        }
    }

    result = query_es(f'{INDICES_PATTERN}/_search', query, 'POST')
    if result and result.get('hits', {}).get('total', {}).get('value', 0) > 0:
        count = result['hits']['total']['value']
        print_success(f"Found {count} documents for version {version}")

        doc = result['hits']['hits'][0]['_source']
        print("\nSample data:")
        print(json.dumps({
            "version": doc.get('version'),
            "benchmark": doc.get('benchmark'),
            "uuid": doc.get('uuid'),
            "timestamp": doc.get('timestamp')
        }, indent=2))
        return True
    else:
        print_error(f"No data found for version {version}")
        return False

def test_mcp_client(version, config):
    """Test 7: Test MCP client API"""
    print_header("Test 7: Test MCP Client API")

    # Test get_orion_configs
    print("Testing get_orion_configs...")
    try:
        response = requests.post(
            f"{MCP_CLIENT_URL}/api/tools/get_orion_configs",
            json={},
            timeout=10
        )
        if response.status_code == 200:
            configs = response.json()
            print_success(f"MCP Client returned {len(configs) if isinstance(configs, list) else 1} configs")
            print(f"Configs: {configs}")
        else:
            print_error(f"MCP Client failed: {response.status_code}")
    except Exception as e:
        print_error(f"MCP Client connection error: {e}")

    # Test openshift_report_on
    print(f"\nTesting openshift_report_on with version={version}...")
    try:
        response = requests.post(
            f"{MCP_CLIENT_URL}/api/tools/openshift_report_on",
            json={
                "versions": version,
                "lookback": "30",
                "config": config
            },
            timeout=30
        )
        if response.status_code == 200:
            result = response.json() if response.text else response.text
            if isinstance(result, str) and "Error" in result:
                print_error(f"Tool returned error: {result[:200]}")
            else:
                print_success("Tool returned data successfully")
                print(f"Result preview: {str(result)[:200]}...")
        else:
            print_error(f"API call failed: {response.status_code}")
    except Exception as e:
        print_error(f"API call error: {e}")

def generate_recommendations(versions, configs):
    """Generate recommendations based on findings"""
    print_header("Summary & Recommendations")

    if versions and configs:
        print_success("Data is available in OpenSearch!\n")

        print(f"{Colors.BLUE}Working Configuration:{Colors.NC}")
        print(f"  ES_SERVER: {ES_SERVER}")
        print(f"  Indices: {INDICES_PATTERN}")
        print(f"  Available Versions: {', '.join(versions[:5])}")
        print(f"  Available Configs: {', '.join(configs[:3])}")

        print(f"\n{Colors.GREEN}Recommended Test Queries:{Colors.NC}\n")

        # Generate sample queries
        sample_version = versions[0]
        sample_config = configs[0] if configs else "cluster-density-v2"

        print("1. Via API:")
        print(f"""
curl -X POST http://localhost:8082/api/tools/openshift_report_on \\
  -H "Content-Type: application/json" \\
  -d '{{
    "versions": "{sample_version}",
    "lookback": "30",
    "config": "{sample_config}"
  }}'
""")

        print("\n2. Via Chat UI:")
        print(f"""
"Show me performance data for OpenShift version {sample_version}
using the {sample_config} configuration from the last 30 days."
""")

        print("\n3. Compare versions:")
        if len(versions) >= 2:
            print(f"""
"Compare performance between versions {versions[0]} and {versions[1]}
for the {sample_config} configuration."
""")

    else:
        print_warning("Limited or no data found\n")

        print(f"{Colors.BLUE}Troubleshooting Steps:{Colors.NC}")
        print("1. Verify ES_SERVER is set correctly")
        print(f"   Current: {ES_SERVER}")
        print("2. Check if indices contain data")
        print(f"   Pattern: {INDICES_PATTERN}")
        print("3. Verify Orion MCP server configuration")
        print("4. Check Orion library field mappings")

def main():
    """Main test execution"""
    print(f"\n{Colors.BLUE}╔════════════════════════════════════════════════════════════╗{Colors.NC}")
    print(f"{Colors.BLUE}║   OpenSearch Data Discovery for Orion MCP (Python)        ║{Colors.NC}")
    print(f"{Colors.BLUE}╚════════════════════════════════════════════════════════════╝{Colors.NC}")

    print(f"\nConfiguration:")
    print(f"  ES_SERVER: {ES_SERVER}")
    print(f"  Indices: {INDICES_PATTERN}")
    print(f"  MCP Client: {MCP_CLIENT_URL}")

    # Run tests
    if not test_cluster_health():
        print_error("\nCluster health check failed. Exiting.")
        sys.exit(1)

    indices = test_indices()
    versions = test_versions()
    config_field, configs = test_configurations()
    sample_doc = test_sample_document()

    # Test specific version if available
    if versions:
        test_version_query(versions[0])

    # Test MCP client if versions and configs available
    if versions and configs:
        test_mcp_client(versions[0], configs[0])

    # Generate recommendations
    generate_recommendations(versions, configs)

    print(f"\n{Colors.GREEN}✓ Tests complete!{Colors.NC}\n")

if __name__ == "__main__":
    main()
