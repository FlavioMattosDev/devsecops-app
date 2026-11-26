pipeline {
    agent any

    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    environment {
        DOCKER_IMAGE    = 'flaviomattos/devsecops-demo'
        IMAGE_TAG       = "v1.0.${env.BUILD_NUMBER}"
        TRIVY_CACHE_DIR = '/opt/trivy-cache'
        OWASP_DATA_DIR  = '/opt/owasp-data'
    }

    stages {
        stage('1. Checkout') {
            steps {
                checkout scm
            }
        }

        stage('2. Unit Tests & Coverage') {
            steps {
                sh '''
                    set -eu
                    python3 -m venv .venv
                    .venv/bin/pip install --upgrade pip
                    .venv/bin/pip install -r requirements-dev.txt
                    .venv/bin/python -m pytest -v --cov=app --cov-report=term --cov-report=xml:coverage.xml
                    rm -rf .venv
                '''
            }
        }

        stage('3. OWASP Dependency-Check') {
            steps {
                // nvdCredentialsId injeta a chave NVD de forma mascarada.
                // --enableExperimental ativa o Pip Analyzer para escanear requirements.txt.
                dependencyCheck(
                    odcInstallation: 'DP-Check',
                    nvdCredentialsId: 'nvd-api-key',
                    additionalArguments: "--scan requirements.txt --enableExperimental --data ${env.OWASP_DATA_DIR} --format XML --format HTML --prettyPrint"
                )
                dependencyCheckPublisher pattern: 'dependency-check-report.xml'
            }
        }

        stage('4. SonarQube Analysis') {
            steps {
                script {
                    def scannerHome = tool 'SonarScanner'
                    withSonarQubeEnv('SonarQube') {
                        // Le automaticamente sonar-project.properties (projectKey=devsecops-demo e coverage.xml)
                        sh "${scannerHome}/bin/sonar-scanner -Dsonar.projectVersion=${env.IMAGE_TAG}"
                    }
                }
            }
        }

        stage('5. SonarQube Quality Gate') {
            steps {
                timeout(time: 3, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        stage('6. Trivy Filesystem Scan') {
            steps {
                // Modo auditoria na Fase 3 (--exit-code 0); na Fase 6 testaremos bloqueio com --exit-code 1
                sh '''
                    set -eu
                    trivy fs \
                      --scanners vuln,misconfig,secret \
                      --severity HIGH,CRITICAL \
                      --skip-dirs .venv \
                      --exit-code 0 \
                      .
                '''
            }
        }

        stage('7. Docker Build') {
            steps {
                sh '''
                    set -eu
                    docker build -t "${DOCKER_IMAGE}:${IMAGE_TAG}" .
                '''
            }
        }

        stage('8. Trivy Image Scan') {
            steps {
                // Varredura da imagem final antes do push para o Docker Hub
                sh '''
                    set -eu
                    trivy image \
                      --severity HIGH,CRITICAL \
                      --ignore-unfixed \
                      --exit-code 0 \
                      "${DOCKER_IMAGE}:${IMAGE_TAG}"
                '''
            }
        }

        stage('9. Docker Push (Docker Hub)') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-creds',
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    // Aspas simples evitam interpolacao insegura de $DOCKER_PASS pelo Groovy
                    sh '''
                        set -eu
                        trap 'docker logout >/dev/null 2>&1 || true' EXIT
                        printf '%s\n' "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                        docker push "${DOCKER_IMAGE}:${IMAGE_TAG}"
                    '''
                }
            }
        }

        stage('10. Trigger Jenkins CD Job (Fase 4)') {
            steps {
                echo "Build CI finalizado com sucesso para ${env.DOCKER_IMAGE}:${env.IMAGE_TAG}."
                echo "Placeholder Fase 4: o disparo automatico do job 'devsecops-cd' sera ativado na proxima fase."
                // Na Fase 4, apos criarmos o job 'devsecops-cd', descomente:
                // build job: 'devsecops-cd',
                //     wait: false,
                //     parameters: [
                //         string(name: 'IMAGE_TAG', value: env.IMAGE_TAG)
                //     ]
            }
        }
    }

    post {
        always {
            sh '''
                rm -rf .venv
                docker rmi "${DOCKER_IMAGE}:${IMAGE_TAG}" 2>/dev/null || true
            '''
        }
        success {
            emailext(
                to: '$DEFAULT_RECIPIENTS',
                subject: "[SUCESSO] Pipeline CI ${env.JOB_NAME} #${env.BUILD_NUMBER} (${env.IMAGE_TAG})",
                body: """O pipeline DevSecOps concluiu com SUCESSO!

- Job: ${env.JOB_NAME}
- Build: #${env.BUILD_NUMBER}
- Imagem publicada: ${env.DOCKER_IMAGE}:${env.IMAGE_TAG}
- Console Output: ${env.BUILD_URL}console
"""
            )
        }
        failure {
            emailext(
                to: '$DEFAULT_RECIPIENTS',
                subject: "[FALHA] Pipeline CI ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                body: """O pipeline DevSecOps FALHOU — verifique os logs para identificar o estagio bloqueado.

- Job: ${env.JOB_NAME}
- Build: #${env.BUILD_NUMBER}
- Console Output: ${env.BUILD_URL}console
"""
            )
        }
    }
}
