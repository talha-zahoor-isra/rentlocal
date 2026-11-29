
# RentLocal — Find. Rent. Call.

**A location-aware rental marketplace built with Django, PostgreSQL/PostGIS, JavaScript, Docker, AWS and Terraform.**

RentLocal is a web-based rental marketplace designed to connect people who need products temporarily with local owners who want to rent them out.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Frontend Architecture](#frontend-architecture)
- [Backend Architecture](#backend-architecture)
- [Database and Geospatial Design](#database-and-geospatial-design)
- [Security and Privacy](#security-and-privacy)
- [Run Locally](#run-locally)
- [API Overview](#api-overview)
- [Testing](#testing)
- [GitHub Actions CI](#github-actions-ci)
- [Docker Deployment](#docker-deployment)
- [AWS Infrastructure with Terraform](#aws-infrastructure-with-terraform)
- [Repository Structure](#repository-structure)
- [Current Scope and Limitations](#current-scope-and-limitations)

---

## Project Overview

Traditional rental arrangements often depend on informal communication, scattered advertisements and manually checking whether an item is available nearby.

RentLocal provides a centralized platform where:

- Owners can register and publish rental listings.
- Renters can browse and search available products.
- Users can select locations and define geographical coverage.
- Rental prices can be configured for different rental periods.
- Eligible renters can contact owners directly.

The platform uses PostgreSQL and PostGIS to support geographical queries and location-aware rental discovery.

**Project Objective:** Build a practical full-stack application while applying professional software development, containerization, continuous integration, infrastructure-as-code and cloud deployment practices.

## Key Features

### User Management
- User registration and login using email.
- Token-based authentication.
- User profile management.
- Logout and token expiration.

### Rental Listings
- Create, update and delete personal listings.
- Browse public listings.
- Search and filter rental products.
- Manage product images.
- Configure hourly, daily, weekly and monthly rental prices.

### Location-Based Functionality
- Country, province, district and city information.
- User-defined geographical locations.
- Map-based location selection.
- Coverage radius for rental listings.
- Distance-aware listing searches using PostGIS.

### Contact and Privacy
- Public listing responses hide owners' phone numbers and email addresses.
- Exact coordinates are not exposed publicly.
- Contact information is released through a protected API endpoint.
- The contact endpoint checks authentication and geographical eligibility.

### Administration
- Django administration panel.
- Admin-managed rental categories.
- Health-check endpoint.
- Starter category seeding command.

---

## System Architecture

RentLocal is divided into frontend, backend, database and infrastructure layers.

### Overall Application Flow

![RentLocal Frontend Flow](docs/diagrams/01-frontend-flow.gif)

The frontend communicates with the Django REST API. The backend validates requests, applies application rules and retrieves or updates database records.

### Backend Request Processing

![RentLocal Backend Flow](docs/diagrams/02-backend-flow.gif)

A typical request passes through authentication and permission checks, application logic and database operations before the API returns a response.

### Database Architecture

![RentLocal Database Flow](docs/diagrams/03-database-flow.gif)

Django ORM communicates with PostgreSQL and its PostGIS extension for relational and geographical operations.

### AWS Infrastructure

![RentLocal AWS Architecture](docs/diagrams/04-aws-architecture.gif)

The Terraform configuration provisions a VPC, public and private subnets, an internet-facing Application Load Balancer, a private application EC2 instance and outbound internet connectivity through a NAT Gateway.

The application stack on the EC2 instance uses Docker Compose with Nginx, Django/Gunicorn and a PostGIS database container.

### GitHub Actions CI Pipeline

![RentLocal GitHub Actions CI](docs/diagrams/05-github-actions-ci.gif)

The CI workflow checks the Django application, applies database migrations and runs automated tests when changes are pushed or pull requests target the `master` branch.

**Note:** The current GitHub Actions workflow performs continuous integration and testing. It does not automatically deploy the application to AWS.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Maps | Leaflet |
| Backend | Python 3.12, Django, Django REST Framework |
| Database | PostgreSQL 16, PostGIS |
| Authentication | Django REST Framework Token Authentication |
| Containers | Docker, Docker Compose |
| Web Server | Nginx |
| Application Server | Gunicorn |
| Cloud Platform | AWS |
| Infrastructure as Code | Terraform |
| CI | GitHub Actions |
| Version Control | Git and GitHub |

---

## Frontend Architecture

The frontend is built using HTML, CSS and vanilla JavaScript. It does not require a JavaScript framework or a frontend build process.

Main responsibilities include:

- Rendering the homepage and rental listings.
- Handling login and registration.
- Searching and filtering products.
- Displaying listing details.
- Managing user profiles and dashboards.
- Supporting map-based location selection.
- Uploading listing images.
- Communicating with the REST API.

### JavaScript Modules

| Module | Responsibility |
|---|---|
| `config.js` | Environment-specific application configuration |
| `api.js` | API requests, authentication headers and error handling |
| `main.js` | Shared UI helpers and page dispatch |
| `auth.js` | Login and registration |
| `location.js` | Location selection and map functionality |
| `pricing.js` | Rental price formatting |
| `search.js` | Homepage search |
| `filters.js` | Listing filters |
| `map.js` | Map functionality |
| `image-upload.js` | Product image uploads |
| `listing-form.js` | Listing creation and editing |
| `pages.js` | Application pages and dashboards |
| `validation.js` | Form validation |
| `navigation.js` | Navigation and mobile menu |

The frontend configuration is maintained in:

`rentlocal-frontend/assets/js/config.js`

---

## Backend Architecture

The backend is developed using Django and Django REST Framework.

It exposes REST API endpoints for authentication, categories, locations, listings, rental prices, images and owner contact.

### Main Django Applications

| Application | Responsibility |
|---|---|
| `accounts` | User accounts, authentication and profiles |
| `categories` | Rental product categories |
| `locations` | User locations and geographical information |
| `listings` | Rental listings, pricing, images, search and contact |

### Backend Responsibilities

- Validate incoming API requests.
- Authenticate users.
- Enforce ownership permissions.
- Apply geographical coverage rules.
- Process image uploads.
- Manage rental prices.
- Interact with PostgreSQL/PostGIS.
- Return structured API responses.

The API health endpoint is:

`GET /api/health/`

---

## Database and Geospatial Design

RentLocal uses PostgreSQL 16 with the PostGIS extension.

PostGIS provides geographical data types and spatial operations required for location-aware functionality.

### Main Data Areas

- Users and authentication tokens.
- Rental categories.
- User-defined locations.
- Rental listings.
- Rental pricing.
- Product images.

### Geospatial Functionality

The application uses geographical coordinates to support:

- Location storage.
- Radius-based searches.
- Distance calculations.
- Coverage-radius validation.
- Approximate public location information.

The database is accessed through Django ORM rather than manually constructing database queries throughout the application.

---

## Security and Privacy

Security and user privacy are important parts of the application design.

### Authentication
- Passwords are hashed using Django's password handling.
- Protected endpoints require token authentication.
- Authentication and contact endpoints are rate-limited.
- Tokens have a configurable expiration period.

### Listing Privacy
- Public responses do not expose owner phone numbers.
- Public responses do not expose owner email addresses.
- Exact coordinates are hidden from public listing responses.
- Public coordinates are rounded to reduce location precision.

### Contact Protection

A renter must be authenticated and satisfy the listing's geographical coverage rules before the contact endpoint releases the owner's phone number.

Owners can access their own listing's exact location.

### Infrastructure Security
- The application EC2 instance is placed in private subnets.
- The ALB is the public entry point.
- Application security-group ingress allows HTTP traffic from the ALB security group.
- EC2 administration uses AWS Systems Manager rather than opening an inbound SSH port.
- Terraform state and environment secrets must remain private.

---

## Run Locally

### Prerequisites

Install the following:

- Windows 10/11 or another supported operating system.
- Docker Desktop.
- Docker Compose.
- Git.
- Python 3, for running the frontend's local HTTP server.

### Step 1 — Clone the Repository

```powershell
git clone https://github.com/talha-zahoor-isra/rentlocal.git

cd rentlocal
```

### Step 2 — Configure Backend Environment

Go to the backend directory:

```powershell
cd rentlocal-backend
```

Create your local `.env` file using the project's environment example, if available.

Configure the required database credentials and Django secret key. Do not commit this file.

The development Docker Compose configuration requires `DB_PASSWORD`.

### Step 3 — Start Backend and Database

```powershell
docker compose up -d
```

Check the running containers:

```powershell
docker compose ps
```

The development stack includes:

- Django backend container.
- PostgreSQL/PostGIS database container.

### Step 4 — Apply Database Migrations

```powershell
docker compose exec backend python manage.py migrate
```

### Step 5 — Seed Starter Categories

Optional:

```powershell
docker compose exec backend python manage.py seed_categories
```

This command adds missing starter categories without duplicating existing ones.

### Step 6 — Create an Administrator

Optional:

```powershell
docker compose exec backend python manage.py createsuperuser
```

### Step 7 — Start the Frontend

Open a second PowerShell window:

```powershell
cd "D:\Rent Local\RentLocal\rentlocal-frontend"

python -m http.server 5500
```

### Step 8 — Open the Application

| Service | URL |
|---|---|
| Frontend | http://localhost:5500 |
| Backend API | http://localhost:8000/api/ |
| Django Admin | http://localhost:8000/admin/ |

### Stop the Development Containers

From the backend directory:

```powershell
docker compose stop
```

**Database warning:** Avoid `docker compose down -v` unless you intentionally want to delete the development database volume and its stored data.

---

## API Overview

The API uses JSON for normal requests and multipart form data for image uploads.

Protected endpoints require:

`Authorization: Token <key>`

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register/` | Register a user |
| POST | `/api/auth/login/` | Authenticate a user |
| POST | `/api/auth/logout/` | Log out |
| GET/PATCH | `/api/auth/profile/` | Retrieve or update profile |
| GET | `/api/categories/` | Retrieve categories |
| GET/POST | `/api/locations/` | List or create locations |
| GET/PUT/PATCH/DELETE | `/api/locations/<id>/` | Manage a location |
| GET | `/api/listings/` | Browse and search listings |
| GET | `/api/listings/<id>/` | Retrieve listing details |
| POST | `/api/listings/` | Create a listing |
| PUT/PATCH/DELETE | `/api/listings/<id>/` | Manage an owned listing |
| GET | `/api/listings/mine/` | Retrieve personal listings |
| POST | `/api/listings/<id>/images/` | Upload listing images |
| DELETE | `/api/listings/<id>/images/<image_id>/` | Delete an image |
| GET/PUT/PATCH | `/api/listings/<id>/prices/` | Retrieve or update prices |
| POST | `/api/listings/<id>/contact/` | Request owner contact information |
| GET | `/api/health/` | Application health check |

### Search Filters

The listing search API supports optional filters:

- `search`
- `category`
- `country`
- `province`
- `district`
- `city`
- `lat`
- `lng`
- `radius_km`
- `page`

---

## Testing

The backend includes automated Django tests.

Run the test suite:

```powershell
docker compose exec backend python manage.py test
```

Run Django system checks:

```powershell
docker compose exec backend python manage.py check
```

Run migrations:

```powershell
docker compose exec backend python manage.py migrate
```

### Browser Testing

The repository also contains a browser-based test at:

`tests/e2e/test_browser.py`

The test requires the frontend and backend to be running.

Install the required test packages:

```powershell
pip install playwright pillow
```

Install Chromium:

```powershell
playwright install chromium
```

Run the browser test from the repository root:

```powershell
python tests/e2e/test_browser.py
```

---

## GitHub Actions CI

The CI workflow is located at:

`.github/workflows/ci.yml`

It runs when code is pushed to `master` or a pull request targets `master`.

### CI Environment

- GitHub-hosted Ubuntu 24.04 runner.
- Python 3.12.
- PostgreSQL 16 with PostGIS.
- GeoDjango system dependencies.
- Python dependencies from `requirements.txt`.

### Pipeline Stages

1. Check out the repository.
2. Configure Python.
3. Install GDAL, GEOS and PROJ dependencies.
4. Install Python requirements.
5. Run Django system checks.
6. Apply database migrations.
7. Run the Django test suite.

The workflow provides automated validation of backend changes before they are merged.

**Deployment distinction:** The current workflow is a CI pipeline. AWS deployment is not automatically triggered by this workflow.

---

## Docker Deployment

The repository contains a separate production-style Compose configuration:

`docker-compose.prod.yml`

It defines three services:

| Service | Responsibility |
|---|---|
| Nginx | Serves frontend files and proxies API requests |
| Backend | Runs Django through Gunicorn |
| Database | PostgreSQL 16 with PostGIS |

Persistent Docker volumes are used for:

- PostgreSQL data.
- Static files.
- Uploaded media.

The production-style configuration uses a separate database volume from the development stack.

It is intended as a single-host deployment arrangement, not a highly available multi-instance database architecture.

The configuration also uses:

- `rentlocal-backend/Dockerfile.prod`
- `rentlocal-backend/.env.production`
- `deploy/nginx.conf`
- `deploy/proxy_params.conf`

Protect production environment files and credentials. Do not publish them to GitHub.

---

## AWS Infrastructure with Terraform

Infrastructure as Code is maintained in:

`my_terraform/`

Terraform provisions the AWS networking, compute, load-balancing and supporting resources.

### AWS Architecture Components

| Component | Purpose |
|---|---|
| VPC | Isolated network using `10.0.0.0/16` |
| Public Subnets | ALB and NAT Gateway placement |
| Private Subnets | Application EC2 placement |
| Internet Gateway | Public subnet internet connectivity |
| NAT Gateway | Outbound internet access for private resources |
| Elastic IP | Static public IP assigned to NAT Gateway |
| Application Load Balancer | Public HTTP/HTTPS entry point |
| EC2 | Private application host |
| IAM Role | EC2 permissions for Systems Manager |
| Security Groups | Control network access |
| ACM | TLS certificate management |
| Random Password Resources | Generate application and database secrets |

The current Terraform design uses two public and two private subnets across two Availability Zones in `us-east-1`.

### Application Hosting

The application EC2 instance is private and does not require an inbound SSH rule.

The EC2 host uses Docker Compose to run the application stack, including Nginx, Django/Gunicorn and PostgreSQL/PostGIS.

**Important architecture distinction:** The current Terraform configuration uses a database container on the application host. It does not provision Amazon RDS, ECR, S3, WAF or a separate bastion host.

### Terraform Files

| File | Responsibility |
|---|---|
| `main.tf` | VPC, subnets, routing, NAT, security groups and IAM |
| `compute.tf` | EC2 application host and bootstrap configuration |
| `alb.tf` | Application Load Balancer and listeners |
| `certificate.tf` | ACM certificate resources |
| `providers.tf` | Terraform and AWS provider configuration |
| `variables.tf` | Configurable infrastructure inputs |
| `outputs.tf` | Infrastructure outputs |
| `user_data.sh.tftpl` | EC2 initialization template |
| `terraform.tfvars.example` | Example variable configuration |
| `.terraform.lock.hcl` | Provider dependency lock file |

### Terraform Commands

Run the following commands from the Terraform directory:

```powershell
cd my_terraform
```

Initialize Terraform:

```powershell
terraform init
```

Check formatting:

```powershell
terraform fmt -check
```

Validate the configuration:

```powershell
terraform validate
```

Review the infrastructure plan:

```powershell
terraform plan
```

Apply infrastructure changes only after reviewing the plan:

```powershell
terraform apply
```

Review outputs:

```powershell
terraform output
```

### Terraform State and Secrets

Terraform state can contain sensitive information, including generated secrets and infrastructure metadata.

The following files must not be committed:

- `terraform.tfstate`
- `terraform.tfstate.backup`
- `terraform.tfvars`
- `.terraform/`
- Environment files containing credentials.

The current Terraform configuration uses local state. Keep a secure backup outside the Git repository before performing infrastructure changes or destruction.

Never publish Terraform state or production secrets to a public repository.

---

## Repository Structure

```text
RentLocal/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── docs/
│   └── diagrams/
│       ├── 01-frontend-flow.gif
│       ├── 02-backend-flow.gif
│       ├── 03-database-flow.gif
│       ├── 04-aws-architecture.gif
│       └── 05-github-actions-ci.gif
│
├── deploy/
│   ├── nginx.conf
│   └── proxy_params.conf
│
├── my_terraform/
│   ├── alb.tf
│   ├── certificate.tf
│   ├── compute.tf
│   ├── main.tf
│   ├── outputs.tf
│   ├── providers.tf
│   ├── variables.tf
│   ├── user_data.sh.tftpl
│   └── terraform.tfvars.example
│
├── rentlocal-backend/
│   ├── apps/
│   │   ├── accounts/
│   │   ├── categories/
│   │   ├── locations/
│   │   └── listings/
│   ├── config/
│   ├── docker-compose.yml
│   ├── Dockerfile
│   ├── Dockerfile.prod
│   └── requirements.txt
│
├── rentlocal-frontend/
│   ├── assets/
│   │   ├── css/
│   │   ├── images/
│   │   └── js/
│   └── index.html
│
├── tests/
│   └── e2e/
│
├── docker-compose.prod.yml
├── .gitignore
└── README.md
```

---

## Current Scope and Limitations

RentLocal's current version focuses on local rental discovery and direct owner contact.

The following are outside the current implemented scope:

- Online payment processing.
- In-app messaging.
- Multiple account roles with separate renter and owner account types.
- Verified device-location attestation.
- Automated AWS deployment through GitHub Actions.
- Managed RDS database architecture.

The geographical contact check uses coordinates supplied by the renter's browser. A determined user may spoof these coordinates, so browser-reported location should not be treated as independently verified identity or physical presence.

---

## Project Goal

RentLocal demonstrates the development and deployment workflow of a full-stack application, combining:

- Frontend development.
- REST API engineering.
- Relational and geospatial database design.
- Authentication and privacy controls.
- Docker containerization.
- Automated CI testing.
- AWS infrastructure provisioning with Terraform.

**RentLocal — Find. Rent. Call.**