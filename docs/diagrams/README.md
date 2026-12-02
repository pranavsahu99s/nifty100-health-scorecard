# Diagrams

Mermaid sources are in `src/`, rendered images sit next to this file (`.png` at 3x for print, `.svg` for scaling).
Re-render after editing a source: `./render.sh`

| File | Diagram | Report section |
|---|---|---|
| `01_system_architecture` | Five-layer system architecture | System Design: High-Level Architecture |
| `02_dfd_level0` | Context diagram (DFD Level 0) | System Analysis: Data Flow Diagrams |
| `03_dfd_level1` | DFD Level 1 (Gane–Sarson notation) | System Analysis: Data Flow Diagrams |
| `04_er_diagram` | Entity-relationship diagram of `scorecard.db` | System Analysis: ER Description |
| `05_flowchart_data_cleaning` | ETL cleaning algorithm | System Design: ETL Design |
| `06_flowchart_scoring` | Health-score algorithm | System Design: Scoring Engine Design |
| `07_sequence_pipeline` | Sequence: `python main.py` run | System Design: Pipeline Interaction |
| `08_sequence_dashboard` | Sequence: screener use in the dashboard | System Design: Dashboard Interaction |
| `09_use_case` | Use-case diagram | System Analysis: Functional Requirements |
| `10_module_dependency` | Python module dependencies (dashed = config / tests) | System Coding: Project Structure |
| `11_gantt_timeline` | Internship work plan, 20 Jun – 20 Aug 2026 | How the Objectives were Achieved: Working Process |
