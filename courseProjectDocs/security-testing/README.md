# Security Testing

These instructions reproduce Michael's dependency scans and Kobe's source-code
security scan. Run the commands in PowerShell from the repository root.

## Michael - OSV Dependency Scans

### Before You Start

Required tools:

- JDK `26.0.2.1` with `JAVA_HOME` set. Use the Maven wrapper included in the repository.
- Python 3 to prepare the dependency inventories.
- OSV-Scanner `2.7.1` for Windows. [Download OSV-Scanner](https://github.com/google/osv-scanner/releases/tag/v2.7.1)

### Run the Baseline Scan

From the security testing checkout, save the path to the inventory helper and create a separate checkout of the baseline commit. This commit uses Jackson `2.22.2`.

```powershell
$inventoryScript = (Resolve-Path .\courseProjectCode\security-testing\build-inventories.py).Path
git worktree add --detach ..\crate-security-baseline 79b47138b2
Push-Location ..\crate-security-baseline
```

Run Maven to resolve the runtime dependencies, then scan the two inventories. These commands require `osv-scanner` on PATH.

```powershell
.\mvnw.cmd -B -ntp -pl "server,app" -am org.apache.maven.plugins:maven-dependency-plugin:3.11.0:tree "-Dscope=runtime" "-DoutputType=json" "-DoutputFile=target/security-runtime-tree.json"
New-Item -ItemType Directory -Force target/security-baseline | Out-Null
python $inventoryScript
osv-scanner scan source --lockfile=target/security-baseline/server.cdx.json --lockfile=target/security-baseline/app.cdx.json --all-packages --format=json --output-file=target/security-baseline/osv-baseline.json
Pop-Location
```

The recorded baseline run checked 52 libraries in `server` and 75 in `app`. It found the same four advisories in both modules. Exit code `1` indicated that the scan found advisories.

### Run the Scan After the Upgrade

From the root of the security testing checkout, check that the shared Jackson version in `pom.xml` is `2.22.3`. Then resolve the runtime dependencies again and scan the updated inventories.

```powershell
.\mvnw.cmd -B -ntp -pl "server,app" -am org.apache.maven.plugins:maven-dependency-plugin:3.11.0:tree "-Dscope=runtime" "-DoutputType=json" "-DoutputFile=target/security-runtime-tree-after.json"
python .\courseProjectCode\security-testing\build-inventories.py --after
osv-scanner scan source --lockfile=target/security-after/server.cdx.json --lockfile=target/security-after/app.cdx.json --all-packages --format=json --output-file=target/security-after/osv-after.json
```

The recorded after-upgrade scan checked the same 52 libraries in `server` and 75 in `app`. It found zero advisories, down from four distinct advisories in the baseline, and returned exit code `0`.

### Run the Jackson Checks

From the root of the checkout with Jackson `2.22.3`, run the existing SQL request, CSV parsing, and signing-key tests.

```powershell
.\mvnw.cmd -B -ntp -T1 -pl server -am "-Dtest=SQLRequestParserTest,CSVLineParserTest,CachingJwkProviderTest" "-Dsurefire.failIfNoSpecifiedTests=false" test
```

The recorded run finished with 25 tests passed and zero failures, errors, or skips.

See the [security testing report](report.md) for the findings and the before-and-after results.

## Kobe - Semgrep Source Scan

I used the Semgrep tool using the `security-audit` ruleset to check
the Java files in Crate for security vunerabilities. For the evidence, I scanned the source files without building while excluding test files.

### Install Semgrep

The evidence is generated using Semgrep 1.187.0.

```powershell
python.exe -m pip install semgrep==1.187.0
```

Semgrep uses a ruleset for findings, so I used "p/security-audit" from Semgreps official registry. The ruleset is saved locally at:

`courseProjectDocs/security-testing/evidence/kobe-semgrep/security-audit.yaml`.

### Run the Scan and Save Results

The command to recreate the results:

```powershell
semgrep.exe scan `
  --config p/security-audit `
  --include '**/src/main/**/*.java' `
  --metrics=off `
  .
```

The scan is limited to production Java source with the include pattern. Semgrep
also applies its Git and ignore-file filtering. Rule metrics
reporting is disabled with `--metrics=off`.

### Read the Results

See the [security testing report](report.md) for the findings and the before-and-after results.