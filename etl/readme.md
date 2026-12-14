# ETL Overview

This project sets up Apache NiFi along with two PostgreSQL databases, TFRS and LCFS, using Docker. It enables data
migration between these databases via NiFi.

## How to Use

## 1. Run Containers:

```bash
$ docker-compose up -d
```

Starts three containers: NiFi, TFRS Database, and Zookeeper.

## 2. Access NiFi:

Go to http://localhost:8091/nifi/

## 3. Load NiFi Template:

In the NiFi UI, upload your template via the Upload Template button in the Operate section.

You can find the template under `templates` directory.

Drag the template onto the canvas.

## 4. Configure Databases:

* In NiFi, click on the Configuration gear in the Operate Box
* Switch to the Controller Services Tab
* Click the configure button on the LCFS and TFRS Databasepool rows to Edit them
* Switch to the properties tab and set "pass" as the password

## 5. Enable Services:

Click the lightning bolt next to all services to Enable them

## 6. Data transfer between OpenShift and local containers:

Copy test/prod/dev data into your local database using the /etl/data-transfer.sh script
This is a bash script that creates a pg_dump .tar file from and openshift postgres container
and imports it into a local postgres container and vice versa

There are # 4 Arguments

- $1 = 'tfrs' or 'lcfs' (application)
- $2 = 'test', 'prod', or 'dev' (environment)
- $3 = 'import' or 'export' (direction of data transfer from openshift to local or vice versa)
- $4 = 'local container name or id'

### example command

- . data-transfer.sh lcfs dev export 398cd4661173
- . data-transfer.sh tfrs prod import 398cd4661173

You will need to be logged into Openshift using oc
for installation of Openshift CLI, refer: https://console.apps.silver.devops.gov.bc.ca/command-line-tools
for login token, refer: https://oauth-openshift.apps.silver.devops.gov.bc.ca/oauth/token/request
You will also need your LCFS postgres docker container running

### Enhanced production imports

`./etl/data-transfer-enhanced.sh lcfs prod import <local_container>` automatically
anonymizes the imported data. If local PostgreSQL does not provide `pgaudit`, the
restore skips its extension and comment entries, including entries with trailing
whitespace in the archive's table of contents.

Protected imports leave out the data of CI applications and pathways, initiative
agreements and designated actions, LCJFIP applications, user login history and
audit logs, along with any rows that reference them. Status and type lookups are
kept. Fuel codes and the compliance schedules that use them are kept, and the
anonymizer masks their contact fields, fuel production facility contacts,
allocation partner contact details and the user names stored on history rows.
Materialized views are rebuilt from the masked data.

If a protected restore or anonymization fails or is interrupted, cleanup drops
and recreates only the local database's `public` schema to remove imported data.
The database itself is preserved. Cleanup errors are reported explicitly.

## 7. Start NiFi Flow:

Click the Start icon to begin the data flow.

## 8. Anonymize Imported LCFS Data (Local/Test Only):

After importing a production data copy into a non-production database, run:

```bash
./anonymize-nonprod.sh --env local
```

Details and full options are documented in:

`etl/ANONYMIZER.md`

## NiFi Monitoring

To monitor your NiFi data flow:

## 1. View Flow Status:

- Check each processor and connection for real-time data on processed, queued, or penalized FlowFiles.
- Click on components for detailed stats and performance metrics.

## 2. Enable Bulletins:

- Configure bulletins to receive alerts (INFO, WARN, ERROR) for any issues that require attention.

## 3. Use Data Provenance:

- Track the lineage of each FlowFile to see its origin, processing steps, and final destination.

## 4. Monitor System Health:

- Use the ## Summary## tab to check overall system health, including memory usage, thread activity, and performance.

## Error Handling

If any records cannot be added to the databases, they will be logged and stored in the `nifi_output` directory.

You can access these failed records for further inspection or troubleshooting.
