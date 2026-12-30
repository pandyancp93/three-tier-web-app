# Three-Tier DevOps Project

React + Nginx frontend, Flask REST API and PostgreSQL database. Jenkins tests, scans, builds and pushes images to Docker Hub, then deploys to an AWS application server over SSH.

## Application server preparation
Create `/opt/three-tier/database` and `/opt/three-tier/.env`:
```
DOCKERHUB_USERNAME=YOUR_DOCKERHUB_USERNAME
POSTGRES_DB=appdb
POSTGRES_USER=appuser
POSTGRES_PASSWORD=REPLACE_WITH_LONG_RANDOM_SECRET
```
Then run `chmod 600 /opt/three-tier/.env`. Never commit this file.

Create two PUBLIC Docker Hub repositories named `three-tier-api` and `three-tier-frontend`.

## Jenkins credentials
- `dockerhub-creds`: Username with password; use a Docker Hub access token as the password.
- `app-server-ssh`: SSH private key for the `deploy` user on the application server.
- Optional `sonarqube-token`: Secret text.

Configure a SonarQube server in Jenkins named `sonarqube` to use the optional analysis stage. Edit the APP_SERVER and public IP placeholders in the Jenkinsfile.

## Jenkins job
Create a Pipeline job, choose **Pipeline script from SCM**, select Git, enter the GitHub repository URL and `main` branch, and set script path to `Jenkinsfile`.

## Network security
Only expose 80/443 publicly on the application server. Keep 5000 and 5432 private. Restrict SSH and Jenkins 8080 to trusted IPs. Do not commit secrets or SSH keys.

## Local tests
Backend: `cd backend && python3 -m pip install -r requirements.txt && python3 -m unittest discover -s tests -v`
Frontend: `cd frontend && npm install && npm run build`

## Database backup
`docker exec three-tier-postgres pg_dump -U appuser appdb > appdb-backup.sql`
Copy backups off-server and test restoration. A Docker volume alone is not a backup.
