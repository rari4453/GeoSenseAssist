<a id="readme-top"></a>

[![Contributors][contributors-shield]][contributors-url]
[![Forks][forks-shield]][forks-url]
[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]

<br />
<div align="center">
  <a href="https://github.com/zuhairsiddiqui/GeoSenseAssist-Project/blob/main/README.md">
    <img src="images/ReadMeLogo.png" alt="Logo" width="20" height="20">
  </a>

# GeoSense Assist

  <p align="center">
    An accessibility-focused math assistant for analyzing geometric shapes, graphs, and equations with multimodal AI, voice navigation, and text-to-speech.
    <br /><br />
    <a href="https://github.com/users/zuhairsiddiqui/projects/1">Sprint 1</a>
    &middot;
    <a href="https://github.com/users/zuhairsiddiqui/projects/6">Sprint 2</a>
    &middot;
    <a href="https://github.com/users/zuhairsiddiqui/projects/7">Sprint 3</a>
    &middot;
    <a href="https://geosenseassist-3f7440326683.herokuapp.com/">Project Link</a>
    &middot;
    <a href="https://github.com/zuhairsiddiqui/GeoSenseAssist-Project/issues/new">Report Issues</a>
  </p>
</div>

<div align="center">

<details>
  <summary><strong>Table of Contents</strong></summary>
  <ol style="display: flex; justify-content: center; padding-left: 0; list-style: none;">
    <li style="margin: 0 20px;"><a href="#about">About</a></li>
    <li style="margin: 0 20px;"><a href="#architecture">Architecture</a></li>
    <li style="margin: 0 20px;"><a href="#tech-stack">Tech Stack</a></li>
    <li style="margin: 0 20px;"><a href="#geosense-instructions">Setup Instructions</a></li>
  </ol>
</details>

</div>

---

## About

<div align="center">

[![GeoSense Assist Screenshot][product-screenshot]](https://geosenseassist-3f7440326683.herokuapp.com/)

</div>

- **Tailored for Math & Geometry:** Designed specifically to help students visualize and understand geometric shapes, graphs, and equations.
- **Accessible by Design:** Combines multimodal AI explanations with browser voice navigation (`voice-nav.js`) and text-to-speech (`quizTTS.js`).
- **Adaptive Learning:** Adjusts explanation depth across K–5, 6–12, and 12+ education levels and generates interactive practice quizzes.

## Architecture

GeoSense Assist is a full-stack Flask web application pairing a voice-enabled HTML/CSS/JavaScript frontend with stateless Google Gemini API (`google-genai`) calls for real-time image analysis and quiz generation. User authentication and submission history are persisted in MySQL, with optional Cloudinary integration for history image thumbnails.

## Tech Stack

[![Flask](https://img.shields.io/badge/Flask-4CAF50?logo=flask)](https://flask.palletsprojects.com/)
[![MySQL Connector](https://img.shields.io/badge/MySQL_Connector-005C84?logo=mysql)](https://dev.mysql.com/downloads/connector/python/)
[![Python Dotenv](https://img.shields.io/badge/python--dotenv-gray)](https://pypi.org/project/python-dotenv/)
[![Pillow](https://img.shields.io/badge/Pillow-blueviolet?logo=python-imaging-library)](https://pillow.readthedocs.io/en/stable/)
[![Werkzeug](https://img.shields.io/badge/Werkzeug-black)](https://werkzeug.palletsprojects.com/)
[![Google Gemini](https://img.shields.io/badge/Google_Gemini_(google--genai)-blueviolet)](https://ai.google.dev/)
[![Cloudinary](https://img.shields.io/badge/Cloudinary-3448C5?logo=cloudinary)](https://cloudinary.com/)
[![Gunicorn](https://img.shields.io/badge/Gunicorn-499848?logo=gunicorn)](https://gunicorn.org/)
[![PyTest](https://img.shields.io/badge/PyTest-red?logo=pytest)](https://docs.pytest.org/en/stable/)

## GeoSense Instructions

**Step 1: Install**

```bash
python -m venv venv && source venv/bin/activate   # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
```

**Step 2: MySQL**

Install MySQL (https://dev.mysql.com/downloads/installer/, or `brew install mysql` on macOS), create a user, and create an empty database for the app.

**Step 3: Gemini Key**

Create an API key in Google AI Studio (https://aistudio.google.com/apikey).

**Step 4: Configure**

Copy `.env.example` to `.env` and fill it in (no quotes around values):

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Signs login sessions. Required when `FLASK_ENV=deployment`. |
| `API_KEY` | Gemini API key (`AIza...`). `GEMINI_MODEL` is optional (default `gemini-3.5-flash-lite`). |
| `MYSQLHOST`, `MYSQLUSER`, `MYSQLPASSWORD`, `MYSQL_DATABASE`, `MYSQLPORT` | Database connection. |
| `CLOUD_NAME`, `IMAGE_API`, `IMAGE_SECRET` | Cloudinary (optional; used for history thumbnails). |
| `FLASK_ENV` | `development` locally, `deployment` on Heroku. |

**Step 5: Create the tables** (safe to re-run)

```bash
python database.py
```

**Step 6: Run**

```bash
python main.py
```

Open the printed URL (`http://127.0.0.1:5000`). To test from another device on your network, run `HOST=0.0.0.0 python main.py`.
In production, the `Procfile` starts the app with `gunicorn main:app`.

**Step 7: Test**

```bash
pytest
```

The test suite uses an in-memory database and mocks Gemini/Cloudinary, so it runs without credentials or network access.

By Manan Puri

<p align="right">(<a href="#readme-top">back to top</a>)</p>

[contributors-shield]: https://img.shields.io/github/contributors/zuhairsiddiqui/GeoSenseAssist-Project?style=for-the-badge
[contributors-url]: https://github.com/zuhairsiddiqui/GeoSenseAssist-Project/graphs/contributors
[forks-shield]: https://img.shields.io/github/forks/zuhairsiddiqui/GeoSenseAssist-Project?style=for-the-badge
[forks-url]: https://github.com/zuhairsiddiqui/GeoSenseAssist-Project/forks
[stars-shield]: https://img.shields.io/github/stars/zuhairsiddiqui/GeoSenseAssist-Project?style=for-the-badge
[stars-url]: https://github.com/zuhairsiddiqui/GeoSenseAssist-Project/stargazers
[issues-shield]: https://img.shields.io/github/issues/zuhairsiddiqui/GeoSenseAssist-Project?style=for-the-badge
[issues-url]: https://github.com/zuhairsiddiqui/GeoSenseAssist-Project/issues

[product-screenshot]: images/GeoSense.png
