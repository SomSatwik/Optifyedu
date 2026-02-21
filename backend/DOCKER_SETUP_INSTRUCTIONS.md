# Docker Setup Instructions for SyllabusGuard Testing

## Installing Docker Desktop on Windows

1. **Download Docker Desktop**
   - Visit: https://www.docker.com/products/docker-desktop/
   - Click "Download for Windows"
   - Download the installer (Docker Desktop Installer.exe)

2. **Install Docker Desktop**
   - Run the installer
   - Follow the installation wizard
   - When prompted, ensure "Use WSL 2 instead of Hyper-V" is selected (recommended)
   - Complete the installation and restart your computer if prompted

3. **Start Docker Desktop**
   - Launch Docker Desktop from the Start menu
   - Wait for Docker to start (you'll see "Docker Desktop is running" in the system tray)
   - You may need to accept the Docker Subscription Service Agreement

4. **Verify Installation**
   Open PowerShell and run:
   ```powershell
   docker --version
   docker compose version
   ```
   You should see version information for both commands.

## Setting Up the Test Database

Once Docker is installed and running:

1. **Navigate to the backend directory**
   ```powershell
   cd backend
   ```

2. **Start PostgreSQL using Docker Compose**
   ```powershell
   docker compose up -d postgres
   ```
   This will:
   - Download the PostgreSQL image (first time only)
   - Create a PostgreSQL container
   - Initialize the database with the schema
   - Run in the background

3. **Verify PostgreSQL is running**
   ```powershell
   docker compose ps
   ```
   You should see the postgres service with status "Up"

4. **Create the test database**
   ```powershell
   docker compose exec postgres psql -U syllabusguard -d syllabusguard -c "CREATE DATABASE syllabusguard_test;"
   docker compose exec postgres psql -U syllabusguard -d syllabusguard_test -f /docker-entrypoint-initdb.d/schema.sql
   ```

## Running the Property Tests

1. **Activate the Python virtual environment**
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

2. **Set the test database URL**
   ```powershell
   $env:TEST_DATABASE_URL="postgresql://syllabusguard:password@localhost:5432/syllabusguard_test"
   ```

3. **Run the audit logging property tests**
   ```powershell
   pytest tests/property/test_analytics_audit_logging.py -v
   ```

   Or run all property tests:
   ```powershell
   pytest tests/property/ -v -m property
   ```

## Expected Test Output

You should see output like:
```
tests/property/test_analytics_audit_logging.py::test_property_15_source_reference_storage PASSED
tests/property/test_analytics_audit_logging.py::test_property_23_audit_log_completeness PASSED
tests/property/test_analytics_audit_logging.py::test_property_24_grounding_validation_recording PASSED
tests/property/test_analytics_audit_logging.py::test_audit_log_retrieval_consistency PASSED
```

## Troubleshooting

### Docker Desktop won't start
- Ensure virtualization is enabled in BIOS
- Check Windows features: Hyper-V or WSL 2 must be enabled
- Restart your computer

### PostgreSQL container fails to start
- Check if port 5432 is already in use:
  ```powershell
  netstat -ano | findstr :5432
  ```
- Stop any existing PostgreSQL services
- Or change the port in docker-compose.yml

### Tests fail with "database not available"
- Verify PostgreSQL is running: `docker compose ps`
- Check the connection: 
  ```powershell
  docker compose exec postgres psql -U syllabusguard -d syllabusguard_test -c "SELECT 1;"
  ```

### Permission errors
- Run PowerShell as Administrator
- Or adjust Docker Desktop settings to allow your user account

## Stopping the Database

When you're done testing:
```powershell
docker compose down
```

To remove all data and start fresh:
```powershell
docker compose down -v
```

## Alternative: Using Docker without Docker Compose

If you prefer to run PostgreSQL directly:
```powershell
docker run -d `
  --name syllabusguard-postgres `
  -e POSTGRES_DB=syllabusguard `
  -e POSTGRES_USER=syllabusguard `
  -e POSTGRES_PASSWORD=password `
  -p 5432:5432 `
  postgres:15-alpine
```

Then create the test database:
```powershell
docker exec syllabusguard-postgres psql -U syllabusguard -d syllabusguard -c "CREATE DATABASE syllabusguard_test;"
```
