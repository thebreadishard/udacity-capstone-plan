@echo off
rem tools\resume_task.cmd (13 Oct 2026) - what the scheduled task CapstoneResumeJobs runs (hidden, through conhost --headless):
rem tools/resume_laptop_jobs.sh in Git Bash; its own log is probes\watch_state\resume.log, this wrapper's stderr goes to resume_task.err
rem stdin and stdout from NUL: headless, bash has no valid handles, and grep 3.12 (Git 2.56, 5 Dec 2026) fails on an invalid stdout
rem ('failed to set file descriptor text/binary mode'), so finished jobs read as unfinished and were relaunched (TASKS 372)
"C:\Program Files\Git\usr\bin\bash.exe" -l "C:\Users\thebr\Documents\CapstonePlan\plans\05_delta-probed-ir-pipeline\tools\resume_laptop_jobs.sh" < NUL > NUL 2>> "C:\Users\thebr\Documents\CapstonePlan\plans\05_delta-probed-ir-pipeline\probes\watch_state\resume_task.err"
