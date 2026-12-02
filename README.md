# NOVA AI – Intelligent AI Voice Assistant

## Project Overview

NOVA AI is a full-stack Django web application that provides an intelligent AI voice assistant interface, inspired by modern AI chat platforms like ChatGPT. The project integrates text-based AI chat with voice recognition and text-to-speech capabilities, allowing users to interact with NOVA AI through both typed and spoken commands.

## Main Objectives

- Provide a responsive, modern AI assistant dashboard interface
- Support both text and voice-based user interaction
- Implement secure local system control through a dedicated Python agent
- Enable offline speech recognition using Vosk model
- Support configurable AI models via OpenRouter API
- Implement 6 specialized AI personas for different use cases
- Provide comprehensive system monitoring and control

## Key Features

### Text Chat
- OpenRouter AI model integration with model selection
- 6 AI personas: Normal, Coding, Interview, Research, Creative, Study
- Conversation persistence and history
- Message search and management
- Regenerate and copy response functionality

### Voice Integration
- Browser-based speech recognition (Web Speech API)
- Offline speech recognition using Vosk model
- Text-to-speech using Edge-TTS and pyttsx3 fallback
- Microphone input with visual feedback
- Voice command recognition and routing
- Voice feedback through spoken responses

### System Control
- Volume control (up, down, mute)
- Application launching from approved allow-list
- Folder opening from approved locations
- Screenshot capture with user confirmation
- System information monitoring (CPU, RAM, disk, OS, battery, uptime)

### AI Personas
- Normal Assistant
- Coding Assistant
- Interview Coach
- Research Assistant
- Creative Assistant
- Study Assistant
- Each with configurable system prompts

### Dashboard
- Dark/light theme toggle with persistent preference
- Collapsible sidebar navigation
- Quick stats and recent activity
- System control panel
- Settings page with appearance, voice, AI, persona, memory, and security sections
- User authentication and profile management

## Technology Stack

### Backend
- Django 6.1.2
- Python 3.13
- SQLite database
- OpenRouter API for AI model access
- psutil for system monitoring
- Vosk for offline speech recognition
- edge-tts and pyttsx3 for text-to-speech

### Frontend
- HTML5, CSS3, JavaScript
- Bootstrap 5 for responsive design
- Bootstrap Icons for icons
- Custom CSS and JavaScript
- Django Template Language (DTL)

### Architecture
- Django backend with authenticated endpoints
- Local Python agent running on 127.0.0.1 only
- authenticated HTTP API communication between Django and agent
- Mermaid diagrams for architecture visualization

## Project Folder Structure

`
NOVA_AI/
├── manage.py          Django project entry point
├── config/            Django project configuration
│   ├── settings.py    Project settings (security-hardened)
│   ├── urls.py        URL routing
│   ├── asgi.py        ASGI configuration
│   └── wsgi.py        WSGI configuration
├── apps/            Django applications (12 total)
│   ├── accounts/      User authentication and profiles
│   ├── dashboard      Main dashboard interface
│   ├── ai_models      OpenRouter AI service
│   ├── conversations  Conversation and message models
│   ├── voice_assistant Voice interaction models
│   ├── ai_models      AI model configurations
│   ├── personas       AI persona definitions
│   ├── memory         Conversation memory management
│   ├── system_control System control models and logs
│   ├── documents      Document management
│   └── settings_app   Settings and preferences
├── local_agent/       Standalone Python agent for system control
│   ├── agent.py       Main agent service
│   ├── config.py      Agent configuration
│   └── test_agent.py  Agent test script
├── templates/         Django HTML templates (5 files)
│   ├── base.html      Base template with theme toggle
│   ├── accounts/login.html    Login page
│   ├── accounts/register.html Registration page
│   ├── dashboard/index.html Dashboard main page
│   └── settings/index.html Settings page
└── static/            Static assets
    ├── css/style.css  Custom styles
    └── js/main.js     Main JavaScript functionality


## Technology Stack

### Backend
- Django 6.1.2
- Python 3.13
- SQLite database
- OpenRouter API for AI model access
- psutil for system monitoring
- edge-tts and pyttsx3 for text-to-speech

### Frontend
- HTML5, CSS3, JavaScript
- Bootstrap 5 for responsive design
- Bootstrap Icons for icons
- Custom CSS and JavaScript
- Django Template Language (DTL)

### Project Folder Structure

`
NOVA_AI/
├── manage.py          Django project entry point
├── config/            Django project configuration
│   ├── settings.py    Project settings (security-hardened)
│   ├── urls.py        URL routing
│   ├── asgi.py        ASGI configuration
│   └── wsgi.py        WSGI configuration
├── apps/            Django applications (12 total)
│   ├── accounts/      User authentication and profiles
│   ├── dashboard      Main dashboard interface
│   ├── ai_models      OpenRouter AI service
│   ├── conversations  Conversation and message models
│   ├── voice_assistant Voice interaction models
│   ├── ai_models      AI model configurations
│   ├── personas       AI persona definitions
│   ├── memory         Conversation memory management
│   ├── system_control System control models and logs
│   ├── documents      Document management
│   └── settings_app   Settings and preferences
├── local_agent/       Standalone Python agent for system control
│   ├── agent.py       Main agent service
│   ├── config.py      Agent configuration
│   └── test_agent.py  Agent test script
├── templates/         Django HTML templates (5 files)
│   ├── base.html      Base template with theme toggle
│   ├── accounts/login.html    Login page
│   ├── accounts/register.html Registration page
│   ├── dashboard/index.html Dashboard main page
│   └── settings/index.html Settings page
└── static/            Static assets
    ├── css/style.css  Custom styles
    └── js/main.js     Main JavaScript functionality
