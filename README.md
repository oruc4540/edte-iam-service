\# EDTE Identity and Entitlement Resolver



\*\*Team 2 | Security and Identity \& Access Management\*\*



\## 1. Project Overview



The EDTE Identity and Entitlement Resolver is a backend service designed to manage and analyse identity and access control relationships.



The service models actors, roles, groups, resources and permissions using a Neo4j graph database. It resolves effective permissions through hierarchical role inheritance and provides explanations of indirect access paths.



It also supports IAM configuration ingestion, role revocation and detection of potentially toxic permission combinations.



\## 2. Features



\- \*\*Identity and role management:\*\* Model actors, roles, resources and their relationships.

\- \*\*Hierarchical role inheritance:\*\* Resolve permissions through multi-level role inheritance.

\- \*\*Effective permissions:\*\* Determine the permissions available to an actor.

\- \*\*Access path explanations:\*\* Identify inheritance paths connecting actors to resources.

\- \*\*Role revocation:\*\* Remove role assignments and their inherited privileges.

\- \*\*Toxic combination detection:\*\* Identify actors holding potentially conflicting permissions across different resources.

\- \*\*Configuration ingestion:\*\* Import IAM configurations from JSON and CSV files.

\- \*\*Command-line interface:\*\* Run ingestion and actor auditing operations.

\- \*\*REST API:\*\* Access IAM functionality through HTTP endpoints.



\## 3. Technology Stack



| Technology | Purpose |

|---|---|

| Python 3.12 | Application development |

| FastAPI | REST API |

| Neo4j 5.x | Graph database |

| Pydantic v2 | Data validation |

| Pytest | Automated testing |

| Testcontainers | Neo4j integration testing |

| Mypy | Strict static type checking |

| GitHub Actions | Continuous integration |



\## 4. Project Structure



```text

edte-iam-service/

├── .github/

│   └── workflows/

│       └── ci.yml

├── data/

│   └── iam\_config.json

├── docker/

├── src/

│   ├── graph/

│   ├── ingestion/

│   ├── models/

│   ├── schemas/

│   ├── services/

│   ├── cli.py

│   ├── config.py

│   └── main.py

├── tests/

│   ├── integration/

│   │   └── test\_iam\_repository.py

│   └── unit/

├── .gitignore

└── pyproject.toml

```



\## 5. Requirements



\- Python 3.12

\- Neo4j 5.x

\- pip

\- Git



\## 6. Installation and Setup



Clone the repository:



```bash

git clone https://github.com/oruc4540/edte-iam-service.git

cd edte-iam-service

```



Create a virtual environment:



```bash

python -m venv .venv

```



Activate it on Windows PowerShell:



```powershell

.venv\\Scripts\\Activate.ps1

```



Install the project and development dependencies:



```bash

python -m pip install --upgrade pip

pip install -e ".\[dev]"

```



\## 7. Environment Configuration



Create a `.env` file in the project root.



Configure the following variables:



```env

NEO4J\_URI=bolt://localhost:7687

NEO4J\_USERNAME=neo4j

NEO4J\_PASSWORD=your\_password

NEO4J\_DATABASE=neo4j

```



Replace `your\_password` with the password configured for your Neo4j instance.



\*\*Important:\*\* The `.env` file contains local configuration and credentials. It should not be committed to GitHub.



Ensure that your Neo4j database is running before starting the application.



\## 8. Running the Application



Start the FastAPI application:



```bash

uvicorn src.main:app --reload

```



The API will be available at:



\- API: http://127.0.0.1:8000

\- Swagger documentation: http://127.0.0.1:8000/docs

\- Health check: http://127.0.0.1:8000/health



\## 9. REST API Endpoints



| Method | Endpoint | Description |

|---|---|---|

| GET | `/health` | Check API availability |

| POST | `/api/v1/iam/ingest` | Ingest IAM configuration |

| GET | `/api/v1/iam/actors/{actor\_urn}/effective-permissions` | Retrieve effective permissions |

| GET | `/api/v1/iam/paths` | Explain actor-to-resource access paths |

| GET | `/api/v1/iam/conflicts/toxic-combinations` | Detect toxic permission combinations |

| DELETE | `/api/v1/iam/actors/{actor\_urn}/roles/{role\_urn}` | Revoke a role assignment |



\### Example requests



Retrieve effective permissions:



```http

GET /api/v1/iam/actors/urn:actor:alex/effective-permissions

```



Retrieve access paths:



```http

GET /api/v1/iam/paths?actor\_urn=urn:actor:alex\&resource\_urn=urn:resource:customers

```



Detect toxic combinations:



```http

GET /api/v1/iam/conflicts/toxic-combinations?rule\_a=READ\&rule\_b=WRITE

```



The Swagger interface provides interactive documentation and allows endpoints to be tested directly.



\## 10. Command-Line Interface



The service supports IAM configuration ingestion through JSON and CSV formats.



Example JSON ingestion:



```bash

python -m src.cli ingest-iam --format json --path data/iam\_config.json

```



Example CSV ingestion:



```bash

python -m src.cli ingest-iam --format csv --path data/csv

```



Audit an actor:



```bash

python -m src.cli audit-actor --urn urn:actor:alex

```



\## 11. Testing



Run the complete test suite:



```bash

python -m pytest

```



Run tests with coverage:



```bash

python -m pytest --cov=src --cov-report=term-missing

```



Run strict static type checking:



```bash

python -m mypy --strict src

```



The test suite includes unit tests and Neo4j integration tests.



Integration tests use Testcontainers to provide a Neo4j test environment and require Docker to be available.



\## 12. Continuous Integration



The project uses GitHub Actions for automated quality checks.



The CI workflow:



1\. Checks out the repository.

2\. Sets up Python 3.12.

3\. Installs project and development dependencies.

4\. Starts a Neo4j service container.

5\. Executes automated tests with coverage.

6\. Runs strict Mypy type checking.



The workflow runs automatically on pushes and pull requests targeting the `main` branch.



\## 13. Repository



GitHub: https://github.com/oruc4540/edte-iam-service



\---



\*\*Project:\*\* EDTE Identity and Entitlement Resolver  

\*\*Team:\*\* Team 2  

\*\*Version:\*\* 0.1.0

