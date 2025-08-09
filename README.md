# 🌟 Laszershow.com

<div align="center">
  <img src="https://laszershow.com/static/laszershow/logo.png" alt="Laszershow Logo" width="300"/>
  <br>
  <strong>A personal portfolio and experimental playground</strong>
</div>

## 📋 Overview

**Laszershow.com** is a personal website designed to showcase projects and serve as a testing ground for new web concepts. Built primarily with open-source technologies, it demonstrates modern web development practices with minimal hosting costs.

## ✨ Features

- 🚀 **Dynamic Content** - Django-powered backend rendering
- 🎨 **Interactive UI** - Responsive design with custom animations
- 🔄 **Real-time Text Effects** - JavaScript-powered typing animations
- 📱 **Mobile Responsive** - Looks great on all devices
- 📝 **Blog Platform** - QA blog with tagging functionality
- 🛠️ **Admin Interface** - Easy content management

## 🔧 Tech Stack

<table>
  <tr>
    <td><strong>Backend</strong></td>
    <td>Django 4.2.9, Python</td>
  </tr>
  <tr>
    <td><strong>Database</strong></td>
    <td>SQLite3 (Development), AWS RDS (Production)</td>
  </tr>
  <tr>
    <td><strong>Frontend</strong></td>
    <td>HTML5, CSS3, JavaScript</td>
  </tr>
  <tr>
    <td><strong>Deployment</strong></td>
    <td>Docker, AWS</td>
  </tr>
  <tr>
    <td><strong>Tooling</strong></td>
    <td>Invoke, Django Extensions</td>
  </tr>
</table>

## 🚀 Getting Started

### Prerequisites

- Python 3.x
- pip
- Git

### Installation

1. **Clone the repository**
``` zsh
git clone https://github.com/laszershow/laszershow.com.git
cd laszershow.com
```

2. **Set up a virtual environment**
``` zsh macOS
python -m venv venv
source venv/bin/activate
```
``` cmd Windows
python -m venv venv
venv\Scripts\activate
```

3. **Install dependencies**
``` zsh
pip install -r requirements.txt
```

4. **Set up environment variables**
   Create a `.env` file in the project root with:
   ``` zsh
   LASZERSHOW_DJANGO_DEV_KEY='secret_key_for_development/testing'
   LASZERSHOW_DJANGO_PROD_KEY='production_secret_key'
   DJANGO_SETTINGS_MODULE=laszershow.settings.development
   ```

5. **Run migrations**
``` zsh
python -m invoke migrate
```

6. **Start the development server**
``` zsh
python -m invoke runserver
```

7. **Visit the site**
   Open your browser and navigate to `http://localhost:8000`

## 🔄 Development Workflow

### Common Tasks

The project uses Invoke for task automation. Here are the most common commands:
``` zsh
# Build for development
python -m invoke docker-build

# Build for production with no cache
python -m invoke docker-build --env=prod --no-cache

# Run in development mode
python -m invoke docker-run

# Run in production mode as a detached container
python -m invoke docker-run --env=prod --detach

# Clean up development resources
python -m invoke docker-clean

# Clean up production resources including volumes
python -m invoke docker-clean --env=prod --volumes

# Get a shell inside the running container
python -m invoke docker-shell

# Set up environment files
python -m invoke setup-env --env=prod
```

## 🌐 Deployment

### Production Setup

1. **Configure production settings**
   Ensure all environment variables are properly set.

2. **Collect static files**
``` zsh
python -m invoke collectstatic
```

3. **Run database migrations**
``` zsh
python -m invoke migrate
```

4. **Using Docker**
``` zsh
docker build -t laszershow .
docker run -p 8000:8000 -env-file .env laszershow
```

## 📦 Project Structure
laszershow.com/
├── home/                 # Main landing page app
├── projects/             # Projects showcase app
├── qa_blog/              # QA blog application
├── laszershow/           # Core project settings
│   ├── settings/         # Segmented settings files
│   ├── static/           # Static assets
│   └── templatetags/     # Custom template tags
├── requirements.txt      # Project dependencies
├── tasks.py              # Invoke tasks
└── manage.py             # Django management script


## 🔒 Security

- HTTPS enforced on production
- CORS properly configured
- HSTS enabled
- XSS protection measures
- Content security policies

## 📄 License

This project is licensed under the [MIT License](LICENSE.txt) - see the LICENSE.txt file for details.

## 👤 About the Creator

Just a regular person that enjoys learning new things:
- Over a decade in software/games QA
- Likes to think in the abstract
- Like, really color-blind
- No formal education in coding/scripting
- Good 'ole fashion trial and error

---

<div align="center">
  <p>Made with 💻 and ✨ by Laszershow</p>
</div>