---
title: "Libreoffice Base — Database management, forms, reports, and data operations"
sidebar_label: "Libreoffice Base"
description: "Database management, forms, reports, and data operations"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Libreoffice Base

Database management, forms, reports, and data operations.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/productivity/libreoffice-base` |
| Path | `optional-skills/productivity/libreoffice-base` |
| Version | `1.0.0` |
| Author | Raphael (adapted from personal via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `libreoffice`, `base`, `database`, `odb`, `sql`, `forms`, `reports`, `uno` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# LibreOffice Base

LibreOffice Base skill for creating, managing, and automating database workflows using the native ODB (OpenDocument Database) format.

## When to Use This Skill

- Creating new databases in ODB format
- Connecting to external databases (MySQL, PostgreSQL, SQLite, etc.)
- Automating database operations and reports
- Creating forms and reports
- Building database applications

## Core Capabilities

### 1. Database Creation
- Create new ODB databases from scratch
- Design tables, views, and relationships
- Create embedded HSQLDB/Firebird databases
- Connect to external databases

### 2. Data Operations
- Import data from CSV, spreadsheets
- Export data to various formats
- Query execution and management
- Batch data processing

### 3. Form and Report Automation
- Create data entry forms
- Design custom reports
- Automate report generation
- Build form templates

### 4. Query and SQL
- Visual query design
- SQL query execution
- Query optimization
- Result set manipulation

### 5. Integration
- Command-line automation
- Python scripting with UNO
- JDBC/ODBC connectivity

## Workflows

### Creating a New Database

**Command-line:**
```bash
soffice --base
```

**Python with UNO:**
```python
import uno

local_ctx = uno.getComponentContext()
resolver = local_ctx.ServiceManager.createInstanceWithContext(
    "com.sun.star.bridge.UnoUrlResolver", local_ctx
)
ctx = resolver.resolve(
    "uno:socket,host=127.0.0.1,port=8100;urp;StarOffice.ComponentContext"
)
smgr = ctx.ServiceManager
desktop = smgr.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
doc = desktop.loadComponentFromURL("private:factory/sdatabase", "_blank", 0, ())
doc.storeToURL("file:///path/to/database.odb", ())
doc.close(True)
```

## Supported Database Types

- HSQLDB (embedded)
- Firebird (embedded)
- MySQL/MariaDB
- PostgreSQL
- SQLite
- ODBC data sources
- JDBC data sources

## Connection Strings

```
# MySQL
sdbc:mysql:jdbc:mysql://localhost:3306/database

# PostgreSQL
sdbc:postgresql://localhost:5432/database

# SQLite
sdbc:sqlite:file:///path/to/database.db

# ODBC
sdbc:odbc:DSN_NAME
```

## Command-Line Reference

```bash
soffice --headless
soffice --base  # Base
```

## Best Practices

1. Use parameterized queries
2. Create indexes for performance
3. Backup databases regularly
4. Use transactions for data integrity
5. Keep private versioned backups; do not commit database contents or credentials
6. Document database schema
7. Use appropriate data types
8. Handle connection errors gracefully

## Limitations

- Verify the actual LibreOffice version, filters, Python UNO binding, and database drivers. Installing unrelated Python libraries does not provide UNO.
- Bind any UNO listener to loopback in a separate task-owned profile and stop it after use; UNO is not an authenticated sandbox. Do not terminate all office processes or expose the listener publicly.
- Opening documents can invoke macros, external links, or embedded content: use approved inputs with macros/updates disabled and isolate untrusted conversions.
- Format conversion may lose layout, formulas, links, notes, multiple sheets/pages, or features. Retain originals.
- Do not automatically install packages, publish documents, or put sensitive records in Git.
