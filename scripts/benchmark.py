import os
import sys
import time
import json

# Append project root to sys.path to resolve imports correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.compressor import compressor_service
from app.services.tokenizer import tokenizer_service

# Define the 500+ word datasets
TECHNICAL_DOC = """
Distributed Systems Architecture: Consistency Models and Consensus Protocols
In the design and implementation of large-scale distributed databases and state machine replication frameworks, ensuring linearizability while maintaining system partition tolerance and high availability represents a fundamental engineering trade-off. This trade-off is formally captured by the CAP Theorem. The CAP theorem states that a distributed system can guarantee at most two of the three properties: consistency, availability, and partition tolerance. To resolve these challenges in enterprise environments, consensus algorithms such as Raft and Paxos are utilized. Raft decomposes the consensus problem into three relatively independent subproblems: leader election, log replication, and safety. A Raft cluster typically consists of five servers, allowing the system to tolerate two failures. At any given time, each server is in one of three states: leader, follower, or candidate. Followers are passive; they issue no requests on their own but respond to incoming RPCs. The leader handles all client requests, managing the log replication process. Candidates are used to elect a new leader during election cycles.

Leader election is triggered by election timeouts. If a follower receives no communication from the current leader within a randomized election timeout period (e.g., 150ms to 300ms), it assumes the leader is dead and transitions to candidate state, incrementing its term counter. The candidate then votes for itself and issues RequestVote RPCs in parallel to all other nodes. A candidate wins an election if it receives votes from a majority of the servers in the full cluster for the same term. Once a candidate wins, it transitions to leader and immediately begins sending empty AppendEntries RPCs as heartbeats to prevent candidates in other nodes from starting new elections.

Log replication is the core process of distributed consensus. When a client sends a write request, the leader appends the command to its log as a new entry. It then issues AppendEntries RPCs in parallel to each of the other servers to replicate the entry. When the entry has been safely replicated to a majority of followers, the leader commits the entry to its state machine and returns the result to the client. The leader tracks the highest index it knows to be committed, and includes that index in subsequent AppendEntries RPCs so that other servers eventually learn and apply it.

To ensure safety, Raft guarantees the Log Matching Property: if two logs contain an entry with the same index and term, then they store the same command and their logs are identical in all entries up through the given index. This is maintained via consistency checks in the AppendEntries RPC. If a follower detects a mismatch (an entry with a different term at the same index), it rejects the RPC. The leader then decrements the nextIndex pointer for that follower and retries until the logs match, at which point it overwrites any conflicting entries in the follower's log.

Furthermore, state machine safety dictates that if a leader has applied a log entry at a given index to its state machine, no other server will ever apply a different log entry for the same index. This is guaranteed by restricting leader election: a voter denies its vote if the candidate's log is less up-to-date than its own. Log status is compared by checking term indices; if logs have different terms, the log with the higher term is more up-to-date. If terms are equal, the longer log is more up-to-date.

In addition to Raft, database architects must choose appropriate consistency levels. Strong consistency guarantees that all reads return the most recent write, but this introduces latency. Weak consistency models, such as eventual consistency, allow reads to return stale data temporarily, optimizing throughput and write performance. In Dynamo-style databases, quorum configurations (R, W, N) allow tuning these parameters dynamically. By selecting W + R > N, strong consistency is achieved because the read set and write set are guaranteed to overlap. If W + R <= N, weak consistency is tolerated, but latency drops dramatically. This demonstrates that modern AI backend engineers must master both consensus mathematics and network topologies.
"""

LEGAL_CONTRACT = """
INDEMNIFICATION, LIMITATION OF LIABILITY, AND INTELLECTUAL PROPERTY RIGHTS CLAUSE
This Master Services Agreement ("Agreement") is entered into by and between the executing parties. Indemnification obligations under this section constitute a material inducement for the parties to enter into this contract. Each Party (the "Indemnifying Party") agrees to defend, indemnify, and hold harmless the other Party, its parent companies, subsidiaries, affiliates, and their respective directors, officers, employees, agents, successors, and permitted assigns (collectively, the "Indemnified Party") from and against any and all losses, damages, liabilities, deficiencies, claims, actions, judgments, settlements, interest, awards, penalties, fines, costs, or expenses of whatever kind, including reasonable attorneys' fees, fees and the costs of enforcing any right to indemnification under this Agreement, and the cost of pursuing any insurance providers (collectively, "Losses"), incurred by the Indemnified Party, arising out of or resulting from any third-party claim, suit, action, or proceeding (each, a "Third-Party Claim") alleging or arising from the Indemnifying Party's material breach of any representation, warranty, covenant, or obligation set forth in this Agreement, or the Indemnifying Party's gross negligence, willful misconduct, or fraud in connection with the performance of its duties.

Specifically, the Provider shall defend, indemnify, and hold harmless the Customer Indemnified Parties from and against any and all Losses arising out of or resulting from any Third-Party Claim alleging that any of the services, deliverables, software, or intellectual property provided by the Provider infringes, misappropriates, or otherwise violates the patent, copyright, trademark, trade secret, or other intellectual property rights of any third party. In the event that a Third-Party Claim of intellectual property infringement is made, or in the Provider's reasonable opinion is likely to be made, the Provider shall, at its sole expense and option, either: (i) procure for the Customer the right to continue using the affected Deliverable or Service; (ii) replace or modify the Deliverable or Service to make it non-infringing while maintaining equivalent performance; or (iii) if options (i) and (ii) are not commercially feasible, terminate this Agreement and refund to the Customer all unearned fees.

The Indemnified Party shall promptly notify the Indemnifying Party in writing of any Third-Party Claim for which it seeks indemnification, provided that any delay in notification shall not relieve the Indemnifying Party of its obligations except to the extent prejudiced thereby. The Indemnifying Party shall have sole control over the defense and settlement of the claim, provided that it shall not enter into any settlement that imposes any liability or obligation on the Indemnified Party without the Indemnified Party's prior written consent. The Indemnified Party shall cooperate reasonably with the defense at the Indemnifying Party's expense.

EXCEPT FOR LIABILITY ARISING FROM A PARTY'S BREACH OF CONFIDENTIALITY UNDER SECTION 8, A PARTY'S INDEMNIFICATION OBLIGATIONS UNDER SECTION 12, OR A PARTY'S GROSS NEGLIGENCE, WILLFUL MISCONDUCT, OR FRAUD, IN NO EVENT SHALL EITHER PARTY BE LIABLE TO THE OTHER PARTY FOR ANY CONSEQUENTIAL, INCIDENTAL, INDIRECT, EXEMPLARY, SPECIAL, OR PUNITIVE DAMAGES, INCLUDING DAMAGES FOR LOST PROFITS, LOSS OF BUSINESS REVENUE, LOSS OF DATA, OR LOSS OF USE, ARISING OUT OF OR IN CONNECTION WITH THIS AGREEMENT, REGARDLESS OF WHETHER SUCH DAMAGES WERE FORESEEABLE OR WHETHER THE PARTY WAS ADVISED OF THE POSSIBILITY OF SUCH DAMAGES, AND REGARDLESS OF THE LEGAL OR EQUITABLE THEORY UPON WHICH THE CLAIM IS BASED.

Subject to the foregoing exclusions and exceptions, each Party's maximum aggregate liability arising out of or related to this Agreement, whether in contract, tort (including negligence), strict liability, or otherwise, shall be strictly limited to the total fees actually paid or payable by the Customer to the Provider in the twelve (12) month period immediately preceding the event giving rise to liability. This limitation of liability represents a fair allocation of risk between the parties and is reflected in the pricing of the Services. The parties acknowledge and agree that they have negotiated this Agreement in good faith, and that the terms and provisions set forth herein represent their mutual understanding and agreement with respect to the subject matter hereof.
"""

CONVERSATIONAL_TRANSCRIPT = """
Engineering Outage Debrief and Post-Mortem Conversation Transcript
Speaker A (Lead SRE): Okay, basically, let's get this post-mortem started because we need to understand what actually happened during the API database outage yesterday afternoon. As you know, the system was essentially down for like 45 minutes, which needless to say is a total disaster for our service level agreements. First of all, who was on call when the initial pager alert went off?
Speaker B (Junior Dev): Um, to be honest, it was me. I was working on that new schema migration for the user billing table, and as a matter of fact, the migration script had just started running like five minutes before the alerts started firing. I actually thought it was just a transient CPU spike, but it turned out the database locks were cascading, for all intents and purposes.
Speaker A: Right, so the migration script was locking the table. Did we not test this migration on staging beforehand?
Speaker C (DBA): We did, but staging only has like 10% of production data volume, so the query execution planner behaved completely differently. Due to the fact that production has millions of rows, the postgres query planner decided to do a sequential scan instead of using the index. In the event that we had run a vacuum before the migration, it might have been okay, but at this point in time, we basically had all database connections saturated.
Speaker A: Saturated connections? That explains why the health checks started failing.
Speaker B: Yeah, the connection pool was completely exhausted, so the api gateways couldn't talk to the DB, and essentially everything fell apart. I tried to roll back the migration, but the rollback script itself got stuck behind the active locks. At the end of the day, I had to manually terminate the migration process.
Speaker C: Having said that, terminating the process was risky because it could have left the database in an inconsistent state, but it did release the locks. After that, database CPU dropped back to normal.
Speaker A: So, what is the plan to ensure this doesn't happen again? We can't have migrations blocking production.
Speaker B: Well, first and foremost, we must configure migrations to run with a lock timeout. If the migration cannot acquire the lock within 2 seconds, it should automatically abort rather than queueing behind other operations.
Speaker C: Exactly. Also, we need to replicate production database statistics to staging so that the query planner doesn't get surprised. We also need to run index updates concurrently.
Speaker A: Okay, sounds good. I will write up these action items in the post-mortem doc. To be completely honest, we got lucky that data corruption didn't happen, but we must be more careful next time. Thanks everyone for jumping on this quickly.
Speaker B: Thanks. I will submit the pull request for the lock timeout configuration today.
Speaker C: Great, and I'll handle the stats syncing script. Talk to you guys later.
Speaker A: Meeting adjourned. Let's make sure the api gateways are monitoring connection pool queues more closely in the future as well.
"""

def run_benchmark():
    datasets = [
        {"name": "Technical Documentation", "text": TECHNICAL_DOC},
        {"name": "Legal Contract Clause", "text": LEGAL_CONTRACT},
        {"name": "Conversational Transcript", "text": CONVERSATIONAL_TRANSCRIPT}
    ]
    
    ratios = [0.3, 0.5, 0.7]
    results = []

    print("\n" + "="*85)
    print(" CONTEXTCOMPRESS - DETAILED ENGINE BENCHMARK RUN")
    print("="*85)
    
    # Print table header
    header = f"{'Dataset Type':<25} | {'Target':<6} | {'Orig Tok':<8} | {'Comp Tok':<8} | {'% Saved':<8} | {'Time (ms)':<9}"
    print(header)
    print("-" * 85)

    for ds in datasets:
        text = ds["text"].strip()
        orig_tokens = tokenizer_service.count_tokens(text)
        
        for ratio in ratios:
            # Measure time in milliseconds
            start_time = time.perf_counter()
            compressed_data = compressor_service.compress(text, ratio)
            end_time = time.perf_counter()
            
            elapsed_ms = (end_time - start_time) * 1000.0
            
            comp_tokens = compressed_data["compressed_token_count"]
            tokens_saved = compressed_data["tokens_saved"]
            percent_saved = (tokens_saved / orig_tokens * 100) if orig_tokens > 0 else 0
            
            # Format row
            row = (
                f"{ds['name']:<25} | "
                f"{ratio:<6.2f} | "
                f"{orig_tokens:<8} | "
                f"{comp_tokens:<8} | "
                f"{percent_saved:<7.1f}% | "
                f"{elapsed_ms:<9.2f}"
            )
            print(row)
            
            # Record metrics
            results.append({
                "dataset_type": ds["name"],
                "target_ratio": ratio,
                "original_token_count": orig_tokens,
                "compressed_token_count": comp_tokens,
                "tokens_saved": tokens_saved,
                "percent_tokens_saved": round(percent_saved, 2),
                "execution_time_ms": round(elapsed_ms, 3),
                "cost_saved_estimation_usd": compressed_data["cost_saved_estimation"]
            })
            
        print("-" * 85)

    # Export metrics to structured JSON file
    output_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "benchmark_results.json"))
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
        
    print(f"\n[SUCCESS] Benchmark complete. Metrics exported to: {output_path}\n")

if __name__ == "__main__":
    run_benchmark()
