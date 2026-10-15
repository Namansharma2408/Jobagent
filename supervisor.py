#!/usr/bin/env python3
"""
5-Hour Continuous Jobagent Supervisor - LinkedIn Only + Outreach
Runs bounded batches on LinkedIn, then switches to outreach.
"""

import subprocess
import time
import sys
import signal
import os
from datetime import datetime, timedelta
from pathlib import Path

class JobagentSupervisor:
    def __init__(self, hours=5, batch_limit=15, cooldown_s=30):
        self.deadline = datetime.now() + timedelta(hours=hours)
        self.batch_limit = batch_limit
        self.cooldown_s = cooldown_s
        self.total_runs = 0
        self.total_attempted = 0
        self.total_confirmed = 0
        self.total_discovered = 0
        self.crashes = 0
        self.recoveries = 0
        self.running = True
        self.current_process = None
        self.linkedin_done = False
        self.phase = "linkedin"  # "linkedin" or "outreach"
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
    def _signal_handler(self, signum, frame):
        print(f"\n[supervisor] Received signal {signum}, shutting down gracefully...")
        self.running = False
        if self.current_process and self.current_process.poll() is None:
            self.current_process.terminate()
            try:
                self.current_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.current_process.kill()
    
    def _time_remaining(self):
        remaining = self.deadline - datetime.now()
        return max(0, remaining.total_seconds())
    
    def _should_continue(self):
        return self.running and self._time_remaining() > 60  # Stop 1 min before deadline
    
    def _clear_outreach_queue(self):
        """Clear the outreach queue before starting outreach phase."""
        print("[supervisor] Clearing outreach queue...")
        try:
            from apps.outreach.people_store import PeopleCandidateStore
            store = PeopleCandidateStore()
            
            # Get all candidates and skip them
            candidates = store.get_outstanding()
            print(f"[supervisor] Found {len(candidates)} outstanding candidates to clear")
            
            for c in candidates:
                url = c.get('profile_url')
                if url:
                    try:
                        store.skip_candidate(url, reason="Queue cleared by supervisor before outreach phase")
                    except Exception as e:
                        print(f"[supervisor] Error skipping {url}: {e}")
            
            print("[supervisor] Outreach queue cleared")
        except Exception as e:
            print(f"[supervisor] Error clearing queue: {e}")
    
    def _run_linkedin_batch(self):
        """Run a single LinkedIn batch."""
        if not self._should_continue():
            return False
            
        remaining_min = self._time_remaining() / 60
        print(f"\n{'='*60}")
        print(f"[supervisor] Starting LinkedIn batch #{self.total_runs + 1}")
        print(f"[supervisor] Time remaining: {remaining_min:.1f} minutes")
        print(f"{'='*60}")
        
        # Run with --limit, --auto-submit, --headless, LinkedIn only
        cmd = [
            sys.executable, "main.py",
            "--boards", "linkedin",
            "--limit", str(self.batch_limit),
            "--auto-submit",
            "--headless"
        ]
        
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path.cwd())
        
        log_file = Path("logs") / f"linkedin_batch_{self.total_runs + 1}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        log_file.parent.mkdir(exist_ok=True)
        
        try:
            with open(log_file, "w") as log:
                log.write(f"Command: {' '.join(cmd)}\n")
                log.write(f"Started: {datetime.now().isoformat()}\n\n")
                
                self.current_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    env=env,
                    cwd=Path.cwd()
                )
                
                # Stream output to both console and log
                output_lines = []
                for line in self.current_process.stdout:
                    print(line, end="")
                    log.write(line)
                    output_lines.append(line)
                
                return_code = self.current_process.wait()
                
                log.write(f"\nExit code: {return_code}\n")
                log.write(f"Finished: {datetime.now().isoformat()}\n")
            
            self.total_runs += 1
            
            if return_code == 0:
                print(f"[supervisor] LinkedIn batch #{self.total_runs} completed successfully")
                self._parse_batch_output(output_lines)
                return True
            else:
                print(f"[supervisor] LinkedIn batch #{self.total_runs} failed with exit code {return_code}")
                self.crashes += 1
                return False
                
        except Exception as e:
            print(f"[supervisor] Batch execution error: {e}")
            self.crashes += 1
            return False
        finally:
            self.current_process = None
    
    def _parse_batch_output(self, lines):
        """Extract key metrics from batch output."""
        self.last_batch_discovered = 0
        self.last_batch_attempted = 0
        self.last_batch_confirmed = 0
        for line in lines:
            if "Application attempts this run:" in line:
                try:
                    self.last_batch_attempted = int(line.split(":")[-1].strip())
                    self.total_attempted += self.last_batch_attempted
                except:
                    pass
            elif "Confirmed applications:" in line:
                try:
                    self.last_batch_confirmed = int(line.split(":")[-1].strip())
                    self.total_confirmed += self.last_batch_confirmed
                except:
                    pass
            elif "Jobs discovered:" in line:
                try:
                    self.last_batch_discovered = int(line.split(":")[-1].strip())
                    self.total_discovered += self.last_batch_discovered
                except:
                    pass
    
    def _cooldown(self):
        """Wait between batches with periodic deadline checks."""
        for _ in range(self.cooldown_s):
            if not self._should_continue():
                break
            time.sleep(1)
    
    def run(self):
        """Main supervisor loop."""
        print(f"[supervisor] Starting 5-hour continuous execution")
        print(f"[supervisor] Deadline: {self.deadline.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"[supervisor] Batch limit: {self.batch_limit} attempts per run")
        print(f"[supervisor] Cooldown: {self.cooldown_s}s between batches")
        print(f"[supervisor] Phase 1: LinkedIn applications (headless)")
        print(f"[supervisor] Phase 2: LinkedIn outreach (headless)")
        
        start_time = datetime.now()
        consecutive_zero_discovery = 0
        max_zero_discovery_switch = 3
        
        # Phase 1: LinkedIn applications
        while self._should_continue() and not self.linkedin_done:
            success = self._run_linkedin_batch()
            
            if success:
                self.recoveries += 1 if self.crashes > 0 else 0
                
                if self.last_batch_discovered == 0 and self.last_batch_attempted == 0:
                    consecutive_zero_discovery += 1
                    print(
                        f"[supervisor] Consecutive zero-discovery batches: "
                        f"{consecutive_zero_discovery}/{max_zero_discovery_switch}"
                    )
                    if consecutive_zero_discovery >= max_zero_discovery_switch:
                        print(
                            f"[supervisor] Switching to outreach phase: "
                            f"LinkedIn consistently discovering 0 jobs "
                            f"(challenge/browser issue detected)"
                        )
                        break
                else:
                    consecutive_zero_discovery = 0
            
            if not self._should_continue():
                break
                
            self._cooldown()
        
        # Phase 2: Outreach (if time remains)
        if self._should_continue():
            self.phase = "outreach"
            self._run_outreach()
        
        # Final report
        elapsed = datetime.now() - start_time
        self._print_final_report(elapsed)
    
    def _print_final_report(self, elapsed):
        print(f"\n{'='*60}")
        print(f"[supervisor] FINAL REPORT")
        print(f"{'='*60}")
        print(f"Total runtime: {elapsed}")
        print(f"Total LinkedIn batches: {self.total_runs}")
        print(f"Total jobs discovered: {self.total_discovered}")
        print(f"Total applications attempted: {self.total_attempted}")
        print(f"Total confirmed submissions: {self.total_confirmed}")
        print(f"Worker crashes: {self.crashes}")
        print(f"Successful recoveries: {self.recoveries}")
        print(f"Deadline: {self.deadline.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
    
    def _run_outreach(self):
        """Run the outreach phase."""
        if not self._should_continue():
            return False
            
        remaining_min = self._time_remaining() / 60
        print(f"\n{'='*60}")
        print(f"[supervisor] Starting OUTREACH phase")
        print(f"[supervisor] Time remaining: {remaining_min:.1f} minutes")
        print(f"{'='*60}")
        
        # First clear the queue
        self._clear_outreach_queue()
        
        # Run outreach with headless mode
        cmd = [
            sys.executable, "main.py",
            "--outreach",
            "--headless",
            "--auto-submit"
        ]
        
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path.cwd())
        
        log_file = Path("logs") / f"outreach_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        log_file.parent.mkdir(exist_ok=True)
        
        try:
            with open(log_file, "w") as log:
                log.write(f"Command: {' '.join(cmd)}\n")
                log.write(f"Started: {datetime.now().isoformat()}\n\n")
                
                self.current_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    env=env,
                    cwd=Path.cwd()
                )
                
                output_lines = []
                for line in self.current_process.stdout:
                    print(line, end="")
                    log.write(line)
                    output_lines.append(line)
                
                return_code = self.current_process.wait()
                
                log.write(f"\nExit code: {return_code}\n")
                log.write(f"Finished: {datetime.now().isoformat()}\n")
            
            if return_code == 0:
                print(f"[supervisor] Outreach completed successfully")
                return True
            else:
                print(f"[supervisor] Outreach failed with exit code {return_code}")
                self.crashes += 1
                return False
                
        except Exception as e:
            print(f"[supervisor] Outreach execution error: {e}")
            self.crashes += 1
            return False
        finally:
            self.current_process = None

if __name__ == "__main__":
    supervisor = JobagentSupervisor(hours=5, batch_limit=15, cooldown_s=30)
    supervisor.run()