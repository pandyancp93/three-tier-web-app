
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
        APP_SERVER = 'deploy@REPLACE_WITH_APP_SERVER_PRIVATE_IP'
        APP_DIR = '/opt/three-tier'
        IMAGE_TAG = "${BUILD_NUMBER}"
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Backend Unit Tests') {
            steps {
                sh '''
                    docker build -t three-tier-api:test ./backend

                    docker run --rm --entrypoint python three-tier-api:test \
                        -m unittest discover -s tests -v
                '''
            }
        }

        stage('Filesystem Security Scan') {
            steps {
                sh '''
                    trivy fs \
                        --scanners vuln,secret,misconfig \
                        --severity HIGH,CRITICAL \
                        --exit-code 1 \
                        .
                '''
            }
        }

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
                            docker run --rm \
                                -e SONAR_HOST_URL="$SONAR_HOST_URL" \
                                -e SONAR_TOKEN="$SONAR_TOKEN" \
                                -v "$WORKSPACE:/usr/src" \
                                sonarsource/sonar-scanner-cli:latest \
                                -Dsonar.projectKey=three-tier-devops \
                                -Dsonar.sources=frontend/src,backend \
                                -Dsonar.exclusions=backend/tests/**
                        '''
                    }
                }
            }
        }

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
                        docker build \
                            -t "$DH_USER/three-tier-api:$IMAGE_TAG" \
                            ./backend

                        docker build \
                            -t "$DH_USER/three-tier-frontend:$IMAGE_TAG" \
                            ./frontend
                    '''
                }
            }
        }

        // UPDATED SECURITY SCAN STAGE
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
                        echo "Scanning API Docker image..."

                        trivy image \
                            --severity HIGH,CRITICAL \
                            --ignore-unfixed \
                            --exit-code 1 \
                            "$DH_USER/three-tier-api:$IMAGE_TAG"

                        echo "API image scan completed."

                        echo "Scanning Frontend Docker image..."

                        trivy image \
                            --severity HIGH,CRITICAL \
                            --ignore-unfixed \
                            --exit-code 1 \
                            "$DH_USER/three-tier-frontend:$IMAGE_TAG"

                        echo "Frontend image scan completed."
                    '''
                }
            }
        }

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
                        echo "$DH_TOKEN" | docker login \
                            -u "$DH_USER" --password-stdin

                        docker push "$DH_USER/three-tier-api:$IMAGE_TAG"

                        docker push "$DH_USER/three-tier-frontend:$IMAGE_TAG"

                        docker logout
                    '''
                }
            }
        }

        stage('Deploy') {
            steps {
                sshagent(credentials: ['app-server-ssh']) {
                    sh '''
                        scp -o StrictHostKeyChecking=accept-new \
                            docker-compose.yml \
                            "$APP_SERVER:$APP_DIR/docker-compose.yml"

                        scp -o StrictHostKeyChecking=accept-new \
                            database/init.sql \
                            "$APP_SERVER:$APP_DIR/database/init.sql"

                        ssh -o StrictHostKeyChecking=accept-new \
                            "$APP_SERVER" \
                            "cd '$APP_DIR' && \
                            IMAGE_TAG='$IMAGE_TAG' docker compose pull && \
                            IMAGE_TAG='$IMAGE_TAG' docker compose up -d --remove-orphans && \
                            docker compose ps"
                    '''
                }
            }
        }

        stage('Health Check') {
            steps {
                sh '''
                    echo "Checking application health..."

                    for n in $(seq 1 18); do

                        if curl --fail --silent \
                            "http://REPLACE_WITH_APP_SERVER_PUBLIC_IP/api/health"; then

                            echo "Health check passed!"
                            exit 0

                        fi

                        echo "Waiting for application..."
                        sleep 10

                    done

                    echo "Health check failed!"
                    exit 1
                '''
            }
        }
    }

    post {
        always {
            sh 'docker image prune -f || true'
        }

        success {
            echo "Deployment succeeded. Image tag: ${IMAGE_TAG}"
        }

        failure {
            echo "Pipeline failed. Check the failed stage and application logs."
        }
    }
}
