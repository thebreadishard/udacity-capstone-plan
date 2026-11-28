# What SURF offers for the anchor calculations — online research, 28 November 2026

For TASKS 339 (the anchor proposal the supervisor asked for). The supervisor may have two routes for her remaining 2026
budget — the university and SURF — and suspected that on SURF's systems we could not choose our own environment or software.
An independent research agent read SURF's, NWO's and the universities' public pages on 28 Nov 2026; this note keeps what it
found, with the source per claim.

**How far to trust it.** SURF's own pages on surf.nl, NWO's call text (PDF) and SURF's two rate lists (PDF) were read in full.
SURF's user wiki (servicedesk.surf.nl/wiki) refused an automated reader, so every wiki fact below is from a search engine's
snippet of the page, marked *[snippet]*; the user can open those pages in a browser. Nothing here was tried on the system.

## 1. The suspicion about software freedom is not supported

Users install their own software in their own space; SURF documents four ways.

- pip into the home folder or a virtual environment *[snippet]* [W5, W6].
- Conda: allowed, not supported — SURF advises not to mix module software and Conda environments and does not guarantee
  locally installed Conda software *[snippet]* [W7].
- EasyBuild in the home folder (`eblocalinstall`); the system's modules are built with EasyBuild on RHEL 9, mostly with the
  `foss` toolchain *[snippet]* [W5, W7].
- Apptainer containers, built without root on a `cbuild` partition; no Docker, no root *[snippet]* [W8].
- Limits that matter: a home quota of 200 GiB and, in a 2023 example, 1,000,000 files — a Conda environment uses many
  files [G1, secondary].
- Not confirmed: whether PySCF or Psi4 are installed as modules; whether compute nodes reach the internet (pip, conda, git
  during a job).

So our own PySCF build (compilers, CMake, a virtual environment) and the Conda package of Psi4 can run there in user space,
as far as the documentation says. It has not been tried by us.

## 2. The system

- Snellius is the national supercomputer; NWO's call covers Snellius, Grid/Spider and the HPC Cloud [S1]. Cartesius appears
  only as its predecessor on a migration page [W1].
- Nodes (NWO's 2024 call, the last that lists them): Genoa thin and fat nodes have 192 cores, Rome nodes 128; thin nodes
  2 GB per core, fat nodes 8 GB per core, high-memory nodes 32 and 64 GB per core [S2]; fat nodes 1 TB, high-memory 4 and
  8 TB [S3].
- A node can be shared. The unit is 16 cores (24 on Genoa nodes *[snippet]*) [S2, W2]; memory follows cores, so a 64 GB job
  takes 32 thin cores or 16 fat cores, a 250 GB job about 32 fat cores.
- Wall time: 120 h per job on the thin partition *[snippet of an older page]* [W3] — not confirmed on the current page.
- Scratch is purged: 6 days local, 14 days shared *[snippet]* [W4].
- Login: a public key uploaded in SURF's portal, an allow-list of IP addresses, otherwise through a door node *[snippet]* [W10].
- Job arrays work [G2]. Not found: the maximum number of queued jobs, queue waiting times.

## 3. Three ways in

| Route | Size | Cost | Lead time | Who applies |
|---|---|---|---|---|
| NWO small application, directly at SURF | up to 1,000,000 SBU [S4] | free | within 2 weeks [S5] | a tenured or tenure-track researcher, or with such a supervisor's signature [S1, S4]; users may be students [S1] |
| The university's direct contract with SURF | by request | 17 EUR per 1,000 SBU in 2026 and 2027 (member rate) [S6, S7] | when the institution's ICT coordinator approves [S8] | UvA and VU have such a contract; at the VU a master's student may request [V1]; the UvA's cap and internal charging were not found |
| NWO large application | above 1,000,000 SBU | free | 2–3 months [S1, S5] | — |

- One SBU is one hour of one thin-node core [S1]. Sixteen cores for an hour cost 16 SBU on a thin node, 24 on a fat node,
  32 or 48 on a high-memory node [S2].
- A small allocation runs one year at most, with one extension of six months; one per service per calendar year; the work
  must start within two months of the allocation; small proposals are 'mainly intended as short pilots' [S1, S5].
- SURF Research Cloud / HPC Cloud gives a machine of one's own (up to 16 cores with 64 GB, high-memory up to 60 cores with
  750 GB *[snippet]* [W9]); the free small grant stops at 50,000 core-hours [S4]; paid, about 37 EUR per 1,000 core-hours
  in 2027 [S6, S7]. A fallback for control, not for volume.

## 4. What it means for us (our arithmetic, not SURF's)

- Our need, as priced on rented servers: 7,200 to 9,600 hours of a 16-core machine, 115,000 to 154,000 core-hours. With the
  memory rule (64 GB jobs take 1.5 to 2 times their cores) that is of the order of 200,000 to 300,000 SBU — a quarter of
  what a free small application may ask.
- Bought at 17 EUR per 1,000 SBU, 1,500 to 2,000 EUR is 88,000 to 118,000 SBU: less than the same money rents at Hetzner
  in vCPU-hours, on stronger cores. The two are not measured against each other.
- Budget year: the two SURF pages differ on whether bought credits last twelve months or expire at the year's end [S6, S7,
  S9] — to be asked of SURF before 2026 money is spent on it.
- An NWO small allocation is not money, so it does not use the supervisor's 2026 budget at all.

## 5. Not found, to be asked

The current partition table (wall time, memory per core); PySCF and Psi4 as modules; internet from compute nodes; limits on
queued jobs and waiting times; the UvA's own procedure, cap and charging; root on a Research Cloud machine; whether the
17 EUR rate is open to one group or only through the institution's contract; the UvA's own cluster for chemistry (no public
page found).

## Sources

- S1 NWO call 2026: https://www.surf.nl/files/2026-01/call-for-proposals-rekentijd-2026-en-def.pdf — call page https://www.nwo.nl/en/calls/computing-time-on-national-computing-facilities-0
- S2 NWO call 2024: https://www.nwo.nl/sites/nwo/files/media-files/Call%20for%20Proposals%20Rekentijd%202024%20EN-def.pdf
- S3 https://www.surf.nl/en/services/compute/snellius-the-national-supercomputer
- S4 https://www.surf.nl/en/small-compute-applications-nwo
- S5 https://www.surf.nl/en/research-it/apply-for-access-to-compute-services
- S6 SURF Services and Rates 2026: https://www.surf.nl/files/2026-02/sf_diensten26_en_update-feb_0.pdf
- S7 SURF Diensten en Tarieven 2027: https://www.surf.nl/files/2026-09/surf-diensten-en-tarieven-2027.pdf
- S8 https://www.surf.nl/en/access-to-computing-and-storage-capacity-via-direct-contract
- S9 https://www.surf.nl/en/direct-access-to-compute-services
- V1 https://rdm.vu.nl/tools/snellius/cost_access.html
- Wiki pages, snippets only: W1 https://servicedesk.surf.nl/wiki/display/WIKI/Cartesius+to+Snellius+changes ·
  W2 https://servicedesk.surf.nl/wiki/plugins/viewsource/viewpagesrc.action?pageId=222464898 ·
  W3 https://servicedesk.surfsara.nl/wiki/display/WIKI/Snellius+usage+and+accounting ·
  W4 https://servicedesk.surf.nl/wiki/pages/viewpage.action?pageId=30661927 ·
  W5 https://servicedesk.surf.nl/wiki/spaces/WIKI/pages/30660236/Installing+your+own+software ·
  W6 https://servicedesk.surf.nl/wiki/pages/viewpage.action?pageId=30660252 ·
  W7 https://servicedesk.surf.nl/wiki/spaces/WIKI/pages/30660267/Software+policy+Snellius ·
  W8 https://servicedesk.surf.nl/wiki/spaces/WIKI/pages/30660251/Apptainer+formerly+Singularity ·
  W9 https://servicedesk.surf.nl/wiki/spaces/WIKI/pages/19825340/SRC+Available+Flavours ·
  W10 https://servicedesk.surf.nl/wiki/plugins/viewsource/viewpagesrc.action?pageId=181076000
- Secondary: G1 https://github.com/c14h19no2/course-module-snellius-fs · G2 https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/tutorial1/Lisa_Cluster.html
