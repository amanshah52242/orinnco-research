# ORINNCO Research
### Research Beyond Boundaries.

**An Integrated Scientific Research & Bioinformatics Platform**

🌐 Live Platform: https://orinnco.com/app/ (forwards to https://orinnco-research.streamlit.app/)

ORINNCO Research is a scientific research platform bringing bioinformatics tools, biological databases, sequence analysis and scientific literature exploration into one workspace.

## Platform Features

### Sequence Analysis
- DNA and RNA sequence analysis
- Protein sequence exploration
- Amino acid analysis

### BLAST Research
- NCBI BLAST integration
- DNA and protein sequence similarity searches
- Personal BLAST history

### Protein Research
- Protein 3D structure visualization
- Protein structure analysis
- Protein sequence exploration

### Scientific Literature
- Literature discovery
- Research paper library
- Research classification

### Research Workspace
- Personal research projects
- Research notes
- Researcher accounts

## Who Can Use ORINNCO?
- Biochemistry students
- Biotechnology researchers
- Molecular biology students
- Bioinformatics learners
- Life science researchers

## Our Vision

To build a globally accessible scientific research ecosystem connecting biological knowledge, computational tools and scientific discovery.

## Technology
- Python
- Streamlit
- Supabase
- NCBI BLAST
- Biological database integrations

## Project Status
**Public Beta**

ORINNCO Research is actively evolving with continuous improvements to its research tools and workflows.

## Access
https://orinnco-research.streamlit.app/

© ORINNCO Research — Research Beyond Boundaries.

---

## Owner setup (one time, after the redesign)

1. **Database:** in Supabase → SQL Editor, run `supabase/migrations/20261218120000_admin_controls.sql`.
   It adds the Premium switch, the "ask to upgrade" option and in-app messages used by the Admin panel.
2. **Admin panel:** open `/admin` while signed in with an email listed in the `ADMIN_EMAILS` secret
   (comma separated). Nobody else can open it. It also needs `SUPABASE_SERVICE_ROLE_KEY` in Streamlit secrets.
3. **Login links that always work:** in Supabase → Authentication → URL Configuration set the Site URL to
   `https://orinnco.com/app` and add `https://orinnco.com/**`, `https://app.orinnco.com/**` and
   `https://orinnco-research.streamlit.app/**` to Redirect URLs (orinnco.com forwards to whichever app server is up; see `deploy/README.md`). Then in Authentication → Email Templates change the link in
   - *Confirm signup* to `{{ .SiteURL }}/?token_hash={{ .TokenHash }}&type=signup`
   - *Reset password* to `{{ .SiteURL }}/?token_hash={{ .TokenHash }}&type=recovery`

   With these links a student can open the email on any phone or browser and is signed in straight away.
   The old links still work, but they only confirm the email and then ask the student to sign in.

## Copyright

Copyright (c) 2026 Aman Shah. All rights reserved. This project is not open source; see [LICENSE](LICENSE).
