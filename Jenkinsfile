
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    parameters {
        booleanParam(
            name: 'ENABLE_SONAR',
            defaultValue: false,
            description: 'Run optional SonarQube analysis'
        )
    }

    environment {
        // CHANGE THESE TWO VALUES
        APP_SERVER = 'deploy@REPLACE_WITH_APP_SERVER_PRIVATE_IP'
        APP_PUBLIC_URL = 'http://REPLACE_WITH_APP_SERVER_PUBLIC_IP'

        APP_DIR = '/opt/three-tier'

        IMAGE_TAG = "${BUILD_NUMBER}"
    }

    stages {

        // ==========================================
        // 1. CHECKOUT SOURCE CODE
        // ==========================================

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        // ==========================================
        // 2. BACKEND UNIT TESTS
        // ==========================================

        stage('Backend Unit Tests') {
            steps {
                sh '''
                    echo "Building backend test image..."

                    docker build \
                        -t three-tier-api:test \
                        ./backend

                    echo "Running backend unit tests..."

                    docker run --rm \
                        --entrypoint python \
                        three-tier-api:test \
                        -m unittest discover -s tests -v

                    echo "Backend tests completed successfully."
                '''
            }
        }

        // ==========================================
        // 3. FILESYSTEM SECURITY SCAN
        // ==========================================

        stage('Filesystem Security Scan') {
            steps {
                sh '''
                    echo "Starting Trivy filesystem scan..."

                    trivy fs \
                        --scanners vuln,secret,misconfig \
                        --severity HIGH,CRITICAL \
                        --exit-code 1 \
                        .

                    echo "Filesystem security scan completed."
                '''
            }
        }

        // ==========================================
        // 4. OPTIONAL SONARQUBE
        // ==========================================

        stage('Optional SonarQube') {

            when {
                expression {
                    return params.ENABLE_SONAR
                }
            }

            steps {
                withSonarQubeEnv('sonarqube') {

                    withCredentials([
                        string(
                            credentialsId: 'sonarqube-token',
                            variable: 'SONAR_TOKEN'
                        )
                    ]) {

                        sh '''
                            echo "Starting SonarQube analysis..."

                            docker run --rm \
                                -e SONAR_HOST_URL="$SONAR_HOST_URL" \
                                -e SONAR_TOKEN="$SONAR_TOKEN" \
                                -v "$WORKSPACE:/usr/src" \
                                sonarsource/sonar-scanner-cli:latest \
                                -Dsonar.projectKey=three-tier-devops \
                                -Dsonar.sources=frontend/src,backend \
                                -Dsonar.exclusions=backend/tests/**

                            echo "SonarQube analysis completed."
                        '''
                    }
                }
            }
        }

        // ==========================================
        // 5. BUILD DOCKER IMAGES
        // ==========================================

        stage('Build Docker Images') {

            steps {

                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-creds',
                        usernameVariable: 'DH_USER',
                        passwordVariable: 'DH_TOKEN'
                    )
                ]) {

                    sh '''
                        set -eu

                        echo "===================================="
                        echo "Building Backend API Image"
                        echo "===================================="

                        docker build --pull \
                            -t "$DH_USER/three-tier-api:$IMAGE_TAG" \
                            ./backend

                        echo "Backend image build successful."

                        echo "===================================="
                        echo "Building Frontend Image"
                        echo "===================================="

                        docker build --pull \
                            -t "$DH_USER/three-tier-frontend:$IMAGE_TAG" \
                            ./frontend

                        echo "Frontend image build successful."

                        echo "===================================="
                        echo "Available Docker Images"
                        echo "===================================="

                        docker images | grep "$DH_USER/three-tier"
                    '''
                }
            }
        }

        // ==========================================
        // 6. DOCKER IMAGE SECURITY SCAN
        // ==========================================

        stage('Docker Image Security Scan') {

            steps {

                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-creds',
                        usernameVariable: 'DH_USER',
                        passwordVariable: 'DH_TOKEN'
                    )
                ]) {

                    sh '''
                        set -eu

                        echo "===================================="
                        echo "Scanning Backend API Image"
                        echo "===================================="

                        trivy image \
                            --scanners vuln \
                            --severity HIGH,CRITICAL \
                            --ignore-unfixed \
                            --exit-code 1 \
                            "$DH_USER/three-tier-api:$IMAGE_TAG"

                        echo "Backend security scan passed."

                        echo "===================================="
                        echo "Scanning Frontend Image"
                        echo "===================================="

                        trivy image \
                            --scanners vuln \
                            --severity HIGH,CRITICAL \
                            --ignore-unfixed \
                            --exit-code 1 \
                            "$DH_USER/three-tier-frontend:$IMAGE_TAG"

                        echo "Frontend security scan passed."

                        echo "All image security scans completed."
                    '''
                }
            }
        }

        // ==========================================
        // 7. PUSH IMAGES TO DOCKER HUB
        // ==========================================

        stage('Push to Docker Hub') {

            steps {

                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-creds',
                        usernameVariable: 'DH_USER',
                        passwordVariable: 'DH_TOKEN'
                    )
                ]) {

                    sh '''
                        set -eu

                        cleanup() {
                            docker logout >/dev/null 2>&1 || true
                        }

                        trap cleanup EXIT

                        echo "Logging in to Docker Hub..."

                        printf '%s' "$DH_TOKEN" | \
                            docker login \
                            -u "$DH_USER" \
                            --password-stdin

                        echo "Pushing Backend API Image..."

                        docker push \
                            "$DH_USER/three-tier-api:$IMAGE_TAG"

                        echo "Pushing Frontend Image..."

                        docker push \
                            "$DH_USER/three-tier-frontend:$IMAGE_TAG"

                        echo "Both images pushed successfully."
                    '''
                }
            }
        }

        // ==========================================
        // 8. DEPLOY USING DOCKER COMPOSE
        // ==========================================

        stage('Deploy') {

            steps {

                sshagent(credentials: ['app-server-ssh']) {

                    sh '''
                        set -eu

                        echo "Starting deployment..."

                        ssh -o StrictHostKeyChecking=accept-new \
                            "$APP_SERVER" \
                            "mkdir -p '$APP_DIR/database'"

                        echo "Copying Docker Compose file..."

                        scp -o StrictHostKeyChecking=accept-new \
                            docker-compose.yml \
                            "$APP_SERVER:$APP_DIR/docker-compose.yml"

                        echo "Copying database initialization file..."

                        scp -o StrictHostKeyChecking=accept-new \
                            database/init.sql \
                            "$APP_SERVER:$APP_DIR/database/init.sql"

                        echo "Pulling latest application images..."

                        ssh -o StrictHostKeyChecking=accept-new \
                            "$APP_SERVER" \
                            "cd '$APP_DIR' && \
                            IMAGE_TAG='$IMAGE_TAG' docker compose pull"

                        echo "Starting application containers..."

                        ssh -o StrictHostKeyChecking=accept-new \
                            "$APP_SERVER" \
                            "cd '$APP_DIR' && \
                            IMAGE_TAG='$IMAGE_TAG' \
                            docker compose up -d --remove-orphans"

                        echo "Deployment container status..."

                        ssh -o StrictHostKeyChecking=accept-new \
                            "$APP_SERVER" \
                            "cd '$APP_DIR' && docker compose ps"

                        echo "Deployment completed."
                    '''
                }
            }
        }

        // ==========================================
        // 9. APPLICATION HEALTH CHECK
        // ==========================================

        stage('Health Check') {

            steps {

                sh '''
                    set -eu

                    echo "Checking application health..."

                    for n in $(seq 1 18); do

                        if curl \
                            --fail \
                            --silent \
                            --show-error \
                            --connect-timeout 5 \
                            --max-time 10 \
                            "$APP_PUBLIC_URL/api/health"; then

                            echo "===================================="
                            echo "APPLICATION HEALTH CHECK PASSED"
                            echo "===================================="

                            exit 0
                        fi

                        echo "Attempt $n failed. Waiting for application..."

                        sleep 10

                    done

                    echo "===================================="
                    echo "APPLICATION HEALTH CHECK FAILED"
                    echo "===================================="

                    exit 1
                '''
            }
        }
    }

    // ==========================================
    // 10. POST BUILD ACTIONS
    // ==========================================

    post {

        always {
            sh 'docker image prune -f || true'
        }

        success {
            echo """
                ====================================
                PIPELINE SUCCESS
                ====================================
                Application: Three-Tier Web App
                Docker Image Tag: ${IMAGE_TAG}
                Deployment: Successful
                ====================================
            """
        }

        failure {
            echo """
                ====================================
                PIPELINE FAILED
                ====================================
                Check the failed stage.
                Review Jenkins Console Output.
                Check Docker and application logs.
                ====================================
            """
        }
    }
}
