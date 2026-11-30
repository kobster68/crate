# Security Testing Report

## Test Scope and Coverage

We used OSV-Scanner to check the third-party Java libraries used at runtime by CrateDB’s `server` and `app` modules. Maven gave us the exact versions of those libraries, including ones brought in by other dependencies. The scan looked for known vulnerabilities in those versions.

The scan covered 52 libraries in `server` and 75 in `app`. The `app` list includes the libraries from `server`. Our scope was limited to the resolved dependencies for those two modules.

### Kobe - Source-Code Security Testing

I used Semgrep Community Edition with the official `p/security-audit` ruleset
to check production Java code for potential security issues, including weak
cryptography. The scan covered 3,609 Git-tracked files matching
`**/src/main/**/*.java` and applied 54 rules. Test files and non-Java
configuration were outside the scope. Findings were reviewed in the source
code to understand their purpose and possible security impact.

## Vulnerability Summary

| Owner | Tool | Title | Type | Severity | Recommended fix |
|---|---|---|---|---|---|
| Michael | OSV-Scanner | Jackson Core can use too much memory when reporting invalid JSON (CVE-2026-89425) | Denial of service in a third-party dependency | High (7.5, per FasterXML) | Upgrade Jackson from `2.22.2` to `2.22.3`. |
| Kobe | Semgrep | SHA-1 used to identify and validate uploaded blobs | Weak cryptography / CWE-328: Use of Weak Hash | Low | Migrate to SHA-256 |

### Michael - Jackson Dependency Finding

OSV-Scanner flagged `jackson-core` `2.22.2` in both `server` and `app`. The issue affects Jackson’s `DataInput` parser. I checked CrateDB’s HTTP SQL request parser and found that it uses Jackson’s `InputStream` parser. I confirmed the affected library version was present, but I could not confirm that CrateDB uses the affected parser. [FasterXML advisory](https://github.com/FasterXML/jackson-core/security/advisories/GHSA-7hhh-6rmp-j9qf)

### Kobe - SHA-1 Blob Finding

Semgrep found SHA-1 hashing in DigestBlob.java:99. CrateDB uses this hash as the files ID.

SHA-1 is potentially weak because two different files can deliberately be made to produce the same fingerprint. This could cause CrateDB to treat different files as the same blob.

Apon further investigation I discovered that existing blobs are rejected rather than overwritten. The overall use of SHA-1 in this case is of low severity. A recommended fix is to migrate to SHA-256, while preserving access to files stored under the old IDs.

## Execution and Results

### Michael - Dependency Scans and Regression Checks

We used OSV-Scanner `2.7.1`. The first scan read the `server` and `app` POM files directly but missed their runtime dependencies. We then used Maven to resolve the dependency versions and converted the two lists into inventories that OSV-Scanner could read.

The baseline scan found four distinct advisories across `jackson-core` and `jackson-databind`. The same four appeared in both modules. We changed the shared Jackson version in the root POM from `2.22.2` to `2.22.3`, regenerated the inventories, and reran the scan. Both runs covered the same libraries.

| Module | Libraries scanned in each run | Baseline advisories | Advisories after upgrade |
|---|---:|---:|---:|
| `server` | 52 | 4 | 0 |
| `app` | 75 | 4 | 0 |

After the upgrade, we ran the existing SQL request, CSV parsing, and signing-key tests. All 25 tests passed, with zero failures, errors, or skips. The dependency scan counts and test summary are recorded in `evidence/results.txt`.

### Kobe - Semgrep Execution

I ran Semgrep 1.187.0 on Windows with Python 3.14.7. An initial scan used
the registry ruleset, followed by a second run using a saved copy of those
rules. Both runs reported the same finding location.

| Tool | Rules applied | Files scanned | Findings | Scanner errors | Exit code |
|---|---:|---:|---:|---:|---:|
| Semgrep 1.187.0 | 54 | 3,609 | 1 | 0 | 0 |

The scan reported approximately 100% of targeted lines parsed. The saved-ruleset
run excluded 4,501 paths that did not match the include pattern and 1,474 paths
matching ignore patterns.

The saved files are in `evidence/kobe-semgrep/`.

## Group Contributions

- Michael - Ran the dependency scans, investigated CVE-2026-89425, and reviewed how CrateDB parses HTTP SQL requests. Updated Jackson to `2.22.3` locally and verified the change by rerunning the scan and running 25 existing tests.
- Kobe - Ran the Semgrep source-code scans, preserved the rules and raw results, investigated SHA-1 use in blob validation and storage, documented the severity, and added reproduction instructions to the README.
