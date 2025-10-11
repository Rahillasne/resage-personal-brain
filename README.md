# ReSage - Personal Life "Second Brain" Assistant

A memory-informed personal productivity assistant built with FastAPI, MongoDB Atlas Vector Search, and a modern web interface. ReSage serves as your extended memory for daily life, remembering everything you've told it and using that context to help you stay organized and productive.

## 🧠 Features

- **Personal Memory Storage**: Store notes, ideas, tasks, goals, and conversations with full context
- **Intelligent Recall**: Ask "What ideas did I have about improving my garden?" and get relevant past thoughts
- **Goal Tracking**: Set personal goals and get progress reminders and check-ins
- **Conversation Memory**: AI that remembers past conversations and builds context over time
- **Temporal Awareness**: Knows when and where things happened in your life
- **Smart Summarization**: Automatically summarizes old memories while preserving key details
- **Unified Dashboard**: Single place to see all your personal data and insights

## 🛠️ Tech Stack

- **Backend**: FastAPI, Python 3.8+
- **AI/ML**: OpenAI GPT-4, LangChain, ChromaDB
- **Database**: MongoDB Atlas with Vector Search
- **Frontend**: HTML5, Tailwind CSS, Vanilla JavaScript
- **Memory Processing**: Intelligent memory encoding and retrieval

## 📦 Quick Start

### Prerequisites

- Python 3.8 or higher
- OpenAI API key
- MongoDB Atlas account (or local MongoDB)

### Installation

1. **Clone and setup**:
   ```bash
   git clone <your-repo-url>
   cd resage
   python setup.py
   ```

2. **Configure environment**:
   ```bash
   # Edit backend/.env file with your credentials
   OPENAI_API_KEY=your_openai_api_key_here
   MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/resage
   ```

3. **Run the application**:
   ```bash
   python run.py
   ```

4. **Open your browser**:
   Navigate to `http://localhost:8000`

## 🎯 Usage

### Add Personal Information
- Record notes, ideas, tasks, and goals
- Share thoughts and experiences
- Set personal commitments and deadlines

### Chat with Your Memory
- Ask questions about your past thoughts and experiences
- Get contextual answers based on your personal history
- Example: "What ideas did I have about improving my garden?"

### Track Goals & Progress
- Set personal goals and get progress reminders
- Check in on commitments you've made
- Review your personal growth over time

## 🏗️ Architecture

```
ReSage/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── models.py            # Pydantic models
│   │   ├── database.py         # MongoDB connection
│   │   ├── memory_service.py   # Personal memory service
│   │   └── document_processor.py # Document parsing (legacy)
│   ├── requirements.txt        # Python dependencies
│   └── env.example             # Environment template
├── frontend/
│   ├── static/
│   │   └── index.html          # Frontend interface
│   └── demo/                   # Sample personal data
├── setup.py                   # Setup script
├── run.py                     # Run script
└── README.md                  # This file
```

## 🔧 API Endpoints

- `POST /api/memory` - Add personal memory
- `POST /api/goal` - Add personal goal
- `POST /api/task` - Add personal task
- `POST /api/chat` - Chat with personal memory
- `POST /api/search` - Search through memories
- `GET /api/dashboard` - Get dashboard data
- `GET /api/memories` - List personal memories
- `GET /api/goals` - List personal goals
- `GET /api/tasks` - List personal tasks
- `PUT /api/task/{id}/complete` - Complete a task
- `PUT /api/goal/{id}/status` - Update goal status

## 🎨 Demo Features

The application includes sample personal data for demonstration:
- Personal goals and aspirations
- Daily thoughts and ideas
- Tasks and to-do items
- Sample memories and experiences

## 🚀 Hackathon Ready

This project is perfect for hackathons because it:
- ✅ Solves a real problem (research organization)
- ✅ Uses cutting-edge AI technology (RAG, embeddings)
- ✅ Has a polished, demo-ready interface
- ✅ Includes comprehensive documentation
- ✅ Can be extended with additional features

## 🔮 Future Enhancements

- [ ] Export to Google Docs/Notion
- [ ] Collaborative research workspaces
- [ ] Advanced citation formatting
- [ ] Document comparison features
- [ ] Research timeline visualization
- [ ] Integration with academic databases

## 📄 License

MIT License - see LICENSE file for details

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

**Built with ❤️ for researchers everywhere**