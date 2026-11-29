# SURF 'Small Compute applications (NWO)' — texts per field, draft of 29 November 2026

The form is online (servicedesk.surf.nl, SURF Access Request Portal), read from the user's four screenshots of 29 Nov 2026.
Its first line: 'Master/Bachelor students are not eligible for NWO grants' — the applicant is the supervisor; the student is
a user of the project. Every number below is an estimate from `probes/results_m1/anchor_ideal_2026-11-29/pyscf_speed/`
and the SURF note of 28 Nov. Fields marked HERS are the supervisor's own data or decision. Nothing has been entered or sent.

## Applicant (HERS)

Title/Degree, First name, Last name, E-mail address (institutional), Phone, Function, Institute (two lists), Department.

For this application: 'I declare that I have a permanent contract with my institution or I have a tenure track agreement'
— if that is her appointment; otherwise the second option, with a signing authority.

SURF contact: leave empty.

## Title of the project

Coupled-cluster reference force fields for a machine-learned correction of the infrared spectra of aromatic molecules

## Scientific Area (HERS, a list)

Chemistry (theoretical / computational chemistry), or Astronomy / astrochemistry if she files her PAH work there.

## NWO or ZonMW number for project (HERS)

Her most recent related NWO grant number, if any.

## Reference number of a previous grant

Leave empty: this is not a continuation.

## Local facilities

[HERS to confirm what her institute offers; a draft:] The project needs about 780,000 core-hours within a year, as
578 independent calculations of 16 cores each, the largest with more than 32 GB of memory. Our own means so far are
rented 16-core cloud servers, on which the first 22 molecules were computed; the full set exceeds that budget many
times over and the capacity available to us locally.

## Scientific project description

Infrared spectra of polycyclic aromatic hydrocarbons and their nitrogen-, oxygen-, sulfur- and phosphorus-containing
relatives are needed to interpret astronomical observations, including those of JWST. Density-functional harmonic
frequencies are affordable for molecules of this kind but are off by tens of cm⁻¹; coupled-cluster frequencies are
accurate but affordable only for small molecules.

We train a neural network that corrects a B3LYP force constant matrix (Hessian) towards a CCSD(T)-quality one. The
network learns from reference Hessians of small aromatic molecules and is then applied to larger ones. Its target is an
error of 2 cm⁻¹ per kind of vibration against the reference level. In a rehearsal with ωB97X as a stand-in reference,
the error of the hardest kind (C–H out-of-plane bending) fell from 3.5 cm⁻¹ with 100 training molecules to 2.9 with 200;
extrapolated, 2 cm⁻¹ needs about 520 to 550 molecules.

We therefore compute a designed set of 600 reference Hessians at CCSD(T)/cc-pVDZ with an MP2 basis-set correction to
ano-pVQZ: aromatic molecules of C, H, N, O, P and S, 114 to 315 cc-pVDZ basis functions, chosen by class (heteroatom in
the ring or in a side group, carbonyls, unsubstituted PAHs). Twenty-two of them exist or are being computed on our own means;
this application covers the other 578. The reference set, the network and the code will be
published openly.

## Technical project requirements

One calculation is the Hessian of one molecule, built from finite differences of analytic gradients: the
symmetry-unique displacements of 6N (N atoms) CCSD(T)/cc-pVDZ gradients, and the same displacements at density-fitted
MP2 in the cc-pVDZ and ano-pVQZ basis sets. Every gradient is an independent, restartable job; a molecule's finished
gradients are kept, so a job that reaches the wall-time limit loses one gradient at most. Molecules are independent of
each other.

A typical job uses 16 cores (CCSD(T)) or 4 cores (MP2). A CCSD(T) gradient takes from half an hour to several hours;
a whole molecule takes from about 25 to about 15,600 core-hours, median about 670. Memory: molecules of up
to 250 basis functions fit the 32 GB of the servers we rent now; the 16 largest, up to 315 basis functions, need more, which we
would measure on a fat node first. Scratch on the node's local disk: up to roughly 100 GB per job, removed at the job's
end. Output: under 1 GB per molecule, under 200 GB in total, copied to our own storage as each molecule finishes; no
long-term storage at SURF is needed.

Total: 578 molecules, estimated at 780,000 core-hours on thin nodes. On eight molecules measured so
far the real time was 0.7 to 1.6 times our estimate, and the largest molecules will run on fat nodes at a higher rate.
We therefore request 1,000,000 SBU on Snellius, CPU only, no GPU.

Software: PySCF (open source), built by us from source in our own space, with our own analytic DF-MP2 gradient, which
we are contributing to PySCF and which is not yet in a release; Python 3.12 with NumPy, SciPy and h5py in a virtual or Conda
environment; compilers and CMake from the system's modules. Psi4 (Conda package) as a second program for cross-checks.
No licensed software.

From SURF we ask no development work: advice on the partition for the high-memory jobs and on submitting many small
jobs (job arrays) within the queue limits.

## Start and end of the project (at SURF) (HERS; format d/MMM/yyyy)

A suggestion: 1/Feb/2027 to 31/Jan/2028 (a small allocation runs one year at most; the work must start within two
months of the allocation).

## Can we make this information public on the SURF/NWO website? (HERS)

Nothing in the texts above is confidential.

## Will you be processing Personal Data in your project?

No.

## Resources

Snellius.

## SANE project type, Additional storage services, Type of tape

Leave empty.

## Do you wish to receive a monthly usage report?

Yes.

## Not known, to settle before sending

- Whether a master's student at another institution may be a user on her project (SURF's call: users may be students;
  the form's first line concerns applicants).
- Which local facilities her institute has, for the 'Local facilities' field.
- Decided by the user on 29 Nov 2026: the request covers the whole list (578 molecules), not only the larger ones. The
  margin under 1,000,000 SBU is then about a quarter: if the real times run at the upper end of our spread (1.6 times)
  the allocation does not cover everything, and an interim raise is not possible above the small application's limit.
- The memory of the 16 largest molecules is not measured; the scratch figure is an estimate.
