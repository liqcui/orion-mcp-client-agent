#!/usr/bin/env python3
"""
Direct Elasticsearch Metrics Query Script

Query performance metrics from Elasticsearch/OpenSearch by UUID.
This script queries ES directly without using the MCP server.

Usage:
    python3 query_es_metrics.py search <uuid>
    python3 query_es_metrics.py compare uuid1 uuid2 uuid3
    python3 query_es_metrics.py list-indices
    python3 query_es_metrics.py metrics <uuid>
"""

import os
import sys
import json
import argparse
import requests
from urllib.parse import urlparse
from requests.auth import HTTPBasicAuth
import urllib3
from typing import Optional, List, Dict, Any
from collections import defaultdict
import statistics

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class ElasticsearchClient:
    """Direct Elasticsearch client for querying metrics"""

    def __init__(self, es_server: str, index_pattern: str = "*kube-burner*,*ripsaw*,*perf*"):
        """
        Initialize Elasticsearch client

        Args:
            es_server: Elasticsearch server URL with credentials
                      Format: https://username:password@host:port
            index_pattern: Comma-separated index patterns to search
        """
        self.es_server = es_server
        self.index_pattern = index_pattern
        self.host = None
        self.auth = None

        self._parse_credentials()

    def _parse_credentials(self):
        """Parse credentials from ES_SERVER URL"""
        parsed = urlparse(self.es_server)

        if parsed.username and parsed.password:
            self.auth = HTTPBasicAuth(parsed.username, parsed.password)
            self.host = f"{parsed.scheme}://{parsed.hostname}"
            if parsed.port:
                self.host += f":{parsed.port}"
        else:
            self.host = self.es_server
            self.auth = None

    def search(self, query: dict, index_pattern: Optional[str] = None, size: int = 100) -> dict:
        """
        Execute a search query

        Args:
            query: Elasticsearch query DSL
            index_pattern: Override default index pattern
            size: Maximum results to return

        Returns:
            Query results dictionary
        """
        index = index_pattern or self.index_pattern
        url = f"{self.host}/{index}/_search"

        query['size'] = size

        try:
            response = requests.post(
                url,
                json=query,
                auth=self.auth,
                verify=False,
                timeout=30,
                headers={'Content-Type': 'application/json'}
            )

            if response.status_code == 200:
                return response.json()
            else:
                return {
                    'error': f"HTTP {response.status_code}",
                    'message': response.text[:500]
                }
        except Exception as e:
            return {
                'error': 'Connection error',
                'message': str(e)
            }

    def search_by_uuid(self, uuid: str, index_pattern: Optional[str] = None, size: int = 1000) -> dict:
        """
        Search for documents by UUID

        Args:
            uuid: UUID to search for
            index_pattern: Optional index pattern override
            size: Maximum results

        Returns:
            Dictionary with search results
        """
        query = {
            "query": {
                "bool": {
                    "should": [
                        {"term": {"uuid": uuid}},
                        {"term": {"uuid.keyword": uuid}}
                    ],
                    "minimum_should_match": 1
                }
            },
            "sort": [{"timestamp": {"order": "desc"}}]
        }

        result = self.search(query, index_pattern, size)

        if 'error' in result:
            return result

        hits = result.get('hits', {}).get('hits', [])

        if not hits:
            return {
                'error': 'UUID not found',
                'uuid': uuid,
                'searched_indices': index_pattern or self.index_pattern
            }

        documents = []
        for hit in hits:
            doc = hit['_source']
            doc['_index'] = hit['_index']
            doc['_score'] = hit.get('_score')
            documents.append(doc)

        return {
            'uuid': uuid,
            'found': len(documents),
            'documents': documents
        }

    def get_indices(self, filter_pattern: Optional[str] = None) -> List[str]:
        """
        List all indices

        Args:
            filter_pattern: Optional pattern to filter indices

        Returns:
            List of index names
        """
        url = f"{self.host}/_cat/indices?format=json"

        try:
            response = requests.get(
                url,
                auth=self.auth,
                verify=False,
                timeout=10
            )

            if response.status_code == 200:
                indices = response.json()
                index_names = [idx['index'] for idx in indices]

                if filter_pattern:
                    index_names = [
                        idx for idx in index_names
                        if filter_pattern.lower() in idx.lower()
                    ]

                return sorted(index_names)
            else:
                return []
        except Exception as e:
            print(f"Error getting indices: {e}", file=sys.stderr)
            return []

    def aggregate_metrics(self, uuid: str, index_pattern: Optional[str] = None) -> dict:
        """
        Get aggregated metrics for a UUID

        Args:
            uuid: UUID to query
            index_pattern: Optional index pattern

        Returns:
            Dictionary of aggregated metrics
        """
        result = self.search_by_uuid(uuid, index_pattern)

        if 'error' in result:
            return result

        # Aggregate metrics by name and labels
        metrics = defaultdict(lambda: defaultdict(list))
        metadata = None

        for doc in result['documents']:
            # Extract metadata from first document
            if metadata is None:
                metadata = {
                    'uuid': doc.get('uuid'),
                    'clusterName': doc.get('clusterName'),
                    'ocpVersion': doc.get('ocpVersion'),
                    'benchmark': doc.get('benchmark'),
                    'jobStatus': doc.get('jobStatus'),
                    'platform': doc.get('platform'),
                    'networkType': doc.get('networkType'),
                    'executionDate': doc.get('executionDate'),
                    'totalNodes': doc.get('totalNodesCount'),
                    'workerNodes': doc.get('workerNodesCount'),
                    'workerType': doc.get('workerNodesType')
                }

            # Collect metric values
            metric_name = doc.get('metricName')
            if metric_name and 'value' in doc:
                # Group by labels if present
                if 'labels' in doc and doc['labels']:
                    label_key = list(doc['labels'].keys())[0]
                    label_val = doc['labels'][label_key]
                    mode = f"{label_key}:{label_val}"
                else:
                    mode = 'aggregate'

                metrics[metric_name][mode].append(doc['value'])

        # Calculate statistics
        aggregated = {}
        for metric_name, modes in metrics.items():
            aggregated[metric_name] = {}
            for mode, values in modes.items():
                aggregated[metric_name][mode] = {
                    'count': len(values),
                    'avg': statistics.mean(values),
                    'min': min(values),
                    'max': max(values),
                    'median': statistics.median(values)
                }

        return {
            'uuid': uuid,
            'metadata': metadata,
            'metrics': aggregated,
            'total_documents': len(result['documents'])
        }


def cmd_search(client: ElasticsearchClient, args):
    """Search for a UUID"""
    result = client.search_by_uuid(args.uuid, args.index)

    if 'error' in result:
        print(f"Error: {result['error']}", file=sys.stderr)
        if 'message' in result:
            print(f"Message: {result['message']}", file=sys.stderr)
        sys.exit(1)

    print(f"Found {result['found']} documents for UUID: {args.uuid}")
    print()

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        # Print summary
        if result['documents']:
            doc = result['documents'][0]
            print("Metadata:")
            print(f"  Cluster: {doc.get('clusterName', 'N/A')}")
            print(f"  OCP Version: {doc.get('ocpVersion', 'N/A')}")
            print(f"  Benchmark: {doc.get('benchmark', 'N/A')}")
            print(f"  Job Status: {doc.get('jobStatus', 'N/A')}")
            print(f"  Platform: {doc.get('platform', 'N/A')}")
            print(f"  Network: {doc.get('networkType', 'N/A')}")
            print(f"  Execution: {doc.get('executionDate', 'N/A')}")
            print()

            # Show unique metric names
            metric_names = set(d.get('metricName') for d in result['documents'] if d.get('metricName'))
            print(f"Unique Metrics ({len(metric_names)}):")
            for metric in sorted(metric_names)[:20]:
                print(f"  - {metric}")

            if len(metric_names) > 20:
                print(f"  ... and {len(metric_names) - 20} more")


def cmd_metrics(client: ElasticsearchClient, args):
    """Get aggregated metrics for a UUID"""
    result = client.aggregate_metrics(args.uuid, args.index)

    if 'error' in result:
        print(f"Error: {result['error']}", file=sys.stderr)
        sys.exit(1)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"UUID: {result['uuid']}")
        print(f"Total Documents: {result['total_documents']}")
        print()

        if result['metadata']:
            print("Metadata:")
            for key, val in result['metadata'].items():
                if val:
                    print(f"  {key}: {val}")
            print()

        print(f"Metrics Summary ({len(result['metrics'])} metric types):")
        print()

        for metric_name in sorted(result['metrics'].keys())[:30]:
            modes = result['metrics'][metric_name]
            print(f"{metric_name}:")
            for mode, stats in list(modes.items())[:5]:
                print(f"  {mode:30s} avg={stats['avg']:.6f} (n={stats['count']}, min={stats['min']:.6f}, max={stats['max']:.6f})")
            if len(modes) > 5:
                print(f"  ... and {len(modes) - 5} more modes")
            print()

        if len(result['metrics']) > 30:
            print(f"... and {len(result['metrics']) - 30} more metrics")


def cmd_compare(client: ElasticsearchClient, args):
    """Compare multiple UUIDs"""
    uuids = args.uuids

    print(f"Comparing {len(uuids)} UUIDs...")
    print()

    # Get metrics for all UUIDs
    all_metrics = {}
    for uuid in uuids:
        result = client.aggregate_metrics(uuid, args.index)
        if 'error' not in result:
            all_metrics[uuid] = result
        else:
            print(f"Warning: Could not fetch UUID {uuid}: {result['error']}", file=sys.stderr)

    if not all_metrics:
        print("Error: No UUIDs found", file=sys.stderr)
        sys.exit(1)

    if args.json:
        print(json.dumps(all_metrics, indent=2))
        return

    # Print comparison table
    print("=" * 120)
    print("UUID COMPARISON")
    print("=" * 120)
    print()

    # Print metadata for each UUID
    for i, (uuid, data) in enumerate(all_metrics.items(), 1):
        metadata = data['metadata']
        print(f"UUID-{i}: {uuid}")
        print(f"  Cluster: {metadata.get('clusterName', 'N/A')}")
        print(f"  OCP Version: {metadata.get('ocpVersion', 'N/A')}")
        print(f"  Benchmark: {metadata.get('benchmark', 'N/A')}")
        print(f"  Status: {metadata.get('jobStatus', 'N/A')}")
        print(f"  Platform: {metadata.get('platform', 'N/A')}")
        print(f"  Execution: {metadata.get('executionDate', 'N/A')}")
        print()

    # Find common metrics
    metric_sets = [set(data['metrics'].keys()) for data in all_metrics.values()]
    common_metrics = set.intersection(*metric_sets) if metric_sets else set()

    print(f"Common Metrics: {len(common_metrics)}")
    print()

    if not common_metrics:
        print("No common metrics found for comparison")
        return

    # Compare common metrics
    print(f"{'Metric Name':<50} {'Mode':<30} ", end="")
    for i in range(len(all_metrics)):
        print(f"UUID-{i+1:>10} ", end="")
    print()
    print("=" * 120)

    for metric_name in sorted(list(common_metrics)[:20]):
        # Get all modes across all UUIDs
        all_modes = set()
        for data in all_metrics.values():
            all_modes.update(data['metrics'][metric_name].keys())

        for mode in sorted(list(all_modes)[:3]):
            print(f"{metric_name:<50} {mode:<30} ", end="")

            for uuid, data in all_metrics.items():
                if mode in data['metrics'][metric_name]:
                    avg_val = data['metrics'][metric_name][mode]['avg']
                    print(f"{avg_val:>10.2e} ", end="")
                else:
                    print(f"{'N/A':>10} ", end="")
            print()


def cmd_list_indices(client: ElasticsearchClient, args):
    """List available indices"""
    indices = client.get_indices(args.filter)

    if args.json:
        print(json.dumps({'indices': indices, 'total': len(indices)}, indent=2))
    else:
        # Categorize indices
        categories = {
            'kube-burner': [],
            'ripsaw': [],
            'perf': [],
            'other': []
        }

        for idx in indices:
            if 'kube-burner' in idx.lower() or 'kube_burner' in idx.lower():
                categories['kube-burner'].append(idx)
            elif 'ripsaw' in idx.lower():
                categories['ripsaw'].append(idx)
            elif 'perf' in idx.lower():
                categories['perf'].append(idx)
            else:
                categories['other'].append(idx)

        print(f"Total Indices: {len(indices)}")
        print()

        for category, idx_list in categories.items():
            if idx_list:
                print(f"{category.upper()} ({len(idx_list)} indices):")
                for idx in idx_list[:10]:
                    print(f"  - {idx}")
                if len(idx_list) > 10:
                    print(f"  ... and {len(idx_list) - 10} more")
                print()


def main():
    parser = argparse.ArgumentParser(
        description='Query Elasticsearch metrics directly',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Search for a UUID
  python3 query_es_metrics.py search 6ccd2597-7e9d-41b8-83d5-e2e79e51020a

  # Get aggregated metrics
  python3 query_es_metrics.py metrics 6ccd2597-7e9d-41b8-83d5-e2e79e51020a

  # Compare multiple UUIDs
  python3 query_es_metrics.py compare uuid1 uuid2 uuid3

  # List indices
  python3 query_es_metrics.py list-indices --filter kube

  # Use custom index pattern
  python3 query_es_metrics.py search uuid1 --index "ospst-*"

  # Output as JSON
  python3 query_es_metrics.py metrics uuid1 --json

Environment Variables:
  ES_SERVER    Elasticsearch server URL (required)
               Format: https://username:password@host:port
  ES_INDEX     Default index pattern (optional)
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Search command
    search_parser = subparsers.add_parser('search', help='Search for a UUID')
    search_parser.add_argument('uuid', help='UUID to search for')
    search_parser.add_argument('--index', '-i', help='Index pattern to search')
    search_parser.add_argument('--json', action='store_true', help='Output as JSON')

    # Metrics command
    metrics_parser = subparsers.add_parser('metrics', help='Get aggregated metrics for UUID')
    metrics_parser.add_argument('uuid', help='UUID to query')
    metrics_parser.add_argument('--index', '-i', help='Index pattern to search')
    metrics_parser.add_argument('--json', action='store_true', help='Output as JSON')

    # Compare command
    compare_parser = subparsers.add_parser('compare', help='Compare multiple UUIDs')
    compare_parser.add_argument('uuids', nargs='+', help='UUIDs to compare')
    compare_parser.add_argument('--index', '-i', help='Index pattern to search')
    compare_parser.add_argument('--json', action='store_true', help='Output as JSON')

    # List indices command
    list_parser = subparsers.add_parser('list-indices', help='List available indices')
    list_parser.add_argument('--filter', '-f', help='Filter pattern')
    list_parser.add_argument('--json', action='store_true', help='Output as JSON')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Get ES_SERVER from environment
    es_server = os.getenv('ES_SERVER')
    if not es_server:
        print("Error: ES_SERVER environment variable not set", file=sys.stderr)
        print("Example: export ES_SERVER='https://username:password@host:port'", file=sys.stderr)
        sys.exit(1)

    # Get default index pattern
    default_index = os.getenv('ES_INDEX', '*kube-burner*,*ripsaw*,*perf*')

    # Create client
    client = ElasticsearchClient(es_server, default_index)

    # Execute command
    if args.command == 'search':
        cmd_search(client, args)
    elif args.command == 'metrics':
        cmd_metrics(client, args)
    elif args.command == 'compare':
        cmd_compare(client, args)
    elif args.command == 'list-indices':
        cmd_list_indices(client, args)


if __name__ == '__main__':
    main()
