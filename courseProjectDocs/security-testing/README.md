# Security Testing

These steps reproduce the CrateDB dependency scans before and after the Jackson upgrade.

## Before You Start

Open PowerShell at the root of the CrateDB repository. You’ll need:

- JDK `26.0.2.1` with `JAVA_HOME` set. Use the Maven wrapper included in the repository.
- Python 3 to prepare the dependency inventories.
- OSV-Scanner `2.7.1` for Windows. [Download OSV-Scanner](https://github.com/google/osv-scanner/releases/tag/v2.7.1)

## Run the Baseline Scan

From the security testing checkout, save the path to the inventory helper and create a separate checkout of the baseline commit. This commit uses Jackson `2.22.2`.

```powershell
$inventoryScript = (Resolve-Path .\courseProjectCode\security-testing\build-inventories.py).Path
git worktree add --detach ..\crate-security-baseline 79b47138b2
Push-Location ..\crate-security-baseline
```

Run Maven to resolve the runtime dependencies, then scan the two inventories. These commands assume `osv-scanner` is on your PATH.

```powershell
.\mvnw.cmd -B -ntp -pl "server,app" -am org.apache.maven.plugins:maven-dependency-plugin:3.11.0:tree "-Dscope=runtime" "-DoutputType=json" "-DoutputFile=target/security-runtime-tree.json"
New-Item -ItemType Directory -Force target/security-baseline | Out-Null
python $inventoryScript
osv-scanner scan source --lockfile=target/security-baseline/server.cdx.json --lockfile=target/security-baseline/app.cdx.json --all-packages --format=json --output-file=target/security-baseline/osv-baseline.json
Pop-Location
```

In our baseline run, OSV-Scanner checked 52 libraries in `server` and 75 in `app`. It found the same four advisories in both modules. Exit code `1` indicated that the scan found advisories.

## Run the Scan After the Upgrade

From the root of the security testing checkout, check that the shared Jackson version in `pom.xml` is `2.22.3`. Then resolve the runtime dependencies again and scan the updated inventories.

```powershell
.\mvnw.cmd -B -ntp -pl "server,app" -am org.apache.maven.plugins:maven-dependency-plugin:3.11.0:tree "-Dscope=runtime" "-DoutputType=json" "-DoutputFile=target/security-runtime-tree-after.json"
python .\courseProjectCode\security-testing\build-inventories.py --after
osv-scanner scan source --lockfile=target/security-after/server.cdx.json --lockfile=target/security-after/app.cdx.json --all-packages --format=json --output-file=target/security-after/osv-after.json
```

Our after-upgrade scan checked the same 52 libraries in `server` and 75 in `app`. It found zero advisories, down from four distinct advisories in the baseline, and returned exit code `0`.

## Run the Jackson Checks

From the root of the checkout with Jackson `2.22.3`, run the existing SQL request, CSV parsing, and signing-key tests.

```powershell
.\mvnw.cmd -B -ntp -T1 -pl server -am "-Dtest=SQLRequestParserTest,CSVLineParserTest,CachingJwkProviderTest" "-Dsurefire.failIfNoSpecifiedTests=false" test
```

Our run finished with 25 tests passed and zero failures, errors, or skips.

See the [security testing report](report.md) for the findings and the before-and-after results.
