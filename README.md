\# LNK – URL Shortener



LNK is a Django-based URL Shortener web application that converts long URLs into short, easy-to-share links.



\## Features



\- Shorten long URLs.

\- User registration and login.

\- Personal user dashboard.

\- Guest URL shortening.

\- Custom URL expiry date and time.

\- Automatic expiry checking.

\- URL redirection.

\- Click tracking.

\- Manual URL deletion.



\## Technologies Used



\- Python

\- Django 5.2

\- HTML5

\- CSS3

\- JavaScript

\- SQLite

\- PostgreSQL (planned for production)



\## Installation



\### 1. Clone the repository



```bash

git clone https://github.com/sinthiaghosh/LNK.git

cd LNK

```



\### 2. Create virtual environment



```bash

python -m venv venv

```



\### 3. Activate virtual environment (Windows)



```powershell

.\\venv\\Scripts\\Activate

```



\### 4. Install dependencies



```bash

pip install -r requirements.txt

```



\### 5. Configure the Django secret key



Set your `DJANGO\_SECRET\_KEY` environment variable locally before running the project.



\### 6. Apply migrations



```bash

python manage.py migrate

```



\### 7. Run the server



```bash

python manage.py runserver

```



Open http://127.0.0.1:8000/ in your browser.



\## Application Pages



| Page | URL |

|---|---|

| Homepage | / |

| Login | /login/ |

| Registration | /register/ |

| Dashboard | /dashboard/ |

| Admin | /admin/ |



\## Database



SQLite is used for local development. PostgreSQL is planned for production.



\## Author



\*\*Sinthia Ghosh\*\*



GitHub: https://github.com/sinthiaghosh



\## Project Status



Core URL-shortening and user-account functionality implemented. Password recovery, production configuration and online deployment are planned.

