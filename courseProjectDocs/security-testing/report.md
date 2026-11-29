# Security Testing Report

## Test Scope and Coverage

We used OSV-Scanner to check the third-party Java libraries used at runtime by CrateDB’s `server` and `app` modules. Maven gave us the exact versions of those libraries, including ones brought in by other dependencies. The scan looked for known vulnerabilities in those versions.

The scan covered 52 libraries in `server` and 75 in `app`. The `app` list includes the libraries from `server`. Our scope was limited to the resolved dependencies for those two modules.

## Vulnerability Summary

| Owner | Title | Type | Severity | Recommended fix |
|---|---|---|---|---|
| Michael | Jackson Core can use too much memory when reporting invalid JSON (CVE-2026-89425) | Denial of service in a third-party dependency | High (7.5, per FasterXML) | Upgrade Jackson from `2.22.2` to `2.22.3`. |

OSV-Scanner flagged `jackson-core` `2.22.2` in both `server` and `app`. The issue affects Jackson’s `DataInput` parser. I checked CrateDB’s HTTP SQL request parser and found that it uses Jackson’s `InputStream` parser. I confirmed the affected library version was present, but I could not confirm that CrateDB uses the affected parser. [FasterXML advisory](https://github.com/FasterXML/jackson-core/security/advisories/GHSA-7hhh-6rmp-j9qf)

## Execution and Results

We used OSV-Scanner `2.7.1`. The first scan read the `server` and `app` POM files directly but missed their runtime dependencies. We then used Maven to resolve the dependency versions and converted the two lists into inventories that OSV-Scanner could read.

The baseline scan found four distinct advisories across `jackson-core` and `jackson-databind`. The same four appeared in both modules. We changed the shared Jackson version in the root POM from `2.22.2` to `2.22.3`, regenerated the inventories, and reran the scan. Both runs covered the same libraries.

| Module | Libraries scanned in each run | Baseline advisories | Advisories after upgrade |
|---|---:|---:|---:|
| `server` | 52 | 4 | 0 |
| `app` | 75 | 4 | 0 |

After the upgrade, we ran the existing SQL request, CSV parsing, and signing-key tests. All 25 tests passed, with zero failures, errors, or skips. [Scan and test evidence](evidence/results.txt)

## Group Contributions

- Michael - Ran the dependency scans, investigated CVE-2026-89425, and reviewed how CrateDB parses HTTP SQL requests. Updated Jackson to `2.22.3` locally and verified the change by rerunning the scan and running 25 existing tests.
- Kobe - Add your finding and how you investigated it.
