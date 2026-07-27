import os

SAMPLE_DOC_CONTENT = """
# Engineering Policy: System Resiliency and Observability Guidelines

## 1. Introduction
The purpose of this engineering policy is to establish standard practices for building resilient, observable, and highly available systems at our organization. All tier-1 and tier-2 services must adhere to these guidelines to ensure reliability and rapid incident resolution.

## 2. High Availability Architecture
All services must be deployed across at least three availability zones (AZs) in our primary cloud region. Load balancing should distribute traffic evenly across these AZs. In the event of an AZ failure, the load balancer must automatically reroute traffic to the healthy zones within 30 seconds.

Stateless services must support auto-scaling. The auto-scaling triggers should be based on CPU utilization (target 70%) and request latency (P95 latency exceeding 200ms for 3 consecutive minutes).

## 3. Observability and Tracing
Every request entering our microservices ecosystem must be tagged with a unique `X-Trace-ID` header. This trace ID must be propagated through all downstream service calls, database queries, and message queues.

### 3.1 Metrics
Services must expose a `/metrics` endpoint in Prometheus format. The following golden signals must be monitored:
- **Latency**: P50, P90, P95, and P99 latency percentiles.
- **Traffic**: Total requests per second (RPS).
- **Errors**: HTTP 5xx error rates, database connection errors, and panic rates.
- **Saturation**: CPU usage, memory usage, and connection pool utilization.

### 3.2 Logging
Logs must be emitted in JSON format to standard output (stdout). Logs must include the `trace_id`, `span_id`, `timestamp`, `level`, and a context dictionary. Do not log personally identifiable information (PII) such as passwords, SSNs, or raw credit card numbers. All PII must be masked before logging.

## 4. Incident Response and SLIs/SLOs
Service Level Indicators (SLIs) are quantitative measures of the level of service provided. Service Level Objectives (SLOs) are the target values for SLIs. 

For all tier-1 services, the SLO for availability is 99.99% uptime per month. The SLO for latency is P95 < 150ms.
If the error budget for a service is depleted by more than 50% in a 30-day rolling window, all feature development must be halted, and engineering effort must be redirected toward reliability improvements.

## 5. Database Resiliency
Databases must be configured with a primary-replica architecture with synchronous replication for critical transactional data and asynchronous replication for read-heavy analytical queries. Database failover must be automated with a Recovery Time Objective (RTO) of less than 2 minutes and a Recovery Point Objective (RPO) of zero data loss for synchronous replicas.
"""

def generate_sample_corpus(output_dir: str = "data"):
    """Generates a sample technical document for ingestion."""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    file_path = os.path.join(output_dir, "engineering_policy.md")
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(SAMPLE_DOC_CONTENT.strip())
        
    print(f"Sample corpus generated at {file_path}")

if __name__ == "__main__":
    generate_sample_corpus()
