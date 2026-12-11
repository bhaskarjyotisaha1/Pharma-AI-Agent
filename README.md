# 💊 Pharma AI Agent

An AI-powered pharmaceutical educational assistant built using Python, SQLite, LangChain, LangGraph, and Groq LLM.

The project aims to provide structured educational information about multiple medical conditions, their documented complications, medicine classes, and related safety considerations.

## 🚀 Project Overview

The Pharma AI Agent combines a structured medical knowledge database with a Large Language Model (LLM) to generate understandable educational responses to medical and pharmaceutical questions.

Users can ask questions about different medical conditions and receive information retrieved from the project's SQLite database.

## ✨ Key Features

- **Multiple Medical Conditions:** Supports educational queries about various medical conditions.
- **Complication Analysis:** Retrieves documented complications associated with identified conditions.
- **Medicine Information:** Provides general educational information about related medicine classes.
- **Medicine Safety:** Retrieves available medicine safety considerations.
- **Emergency Awareness:** Includes basic emergency warning phrase detection.
- **AI-Powered Responses:** Uses Groq LLM to generate structured explanations.
- **Database Integration:** Uses SQLite to store and retrieve medical information.
- **LangGraph Workflow:** Organizes the agent into separate processing nodes.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| SQLite | Structured medical database |
| LangChain | LLM integration |
| LangGraph | Agent workflow orchestration |
| Groq API | LLM inference |
| TypedDict | Agent state management |
| Python-dotenv | Environment variable management |
| CSV | Medical dataset storage |

## 🏗️ Project Architecture

The agent follows a sequential LangGraph workflow.

1. **Query Analysis:** Identifies a supported medical condition in the user's question.
2. **Condition Analysis:** Retrieves condition-related information from SQLite.
3. **Pharmaceutical Information:** Retrieves documented complications and associated medicine classes.
4. **Safety Analysis:** Retrieves medicine safety and emergency information.
5. **Response Generation:** Uses Groq LLM to generate an educational response based on retrieved information.

## 📂 Project Structure

```text
Pharma-AI-Agent/
│
├── agent/
│   ├── __init__.py
│   ├── nodes.py
│   ├── state.py
│   └── workflow.py
│
├── datasets/
│   ├── medical_conditions.csv
│   ├── medical_complications.csv
│   ├── medicines.csv
│   ├── condition_medicines.csv
│   ├── medicine_safety.csv
│   ├── medical_emergencies.csv
│   └── medical_sources.csv
│
├── database.py
├── test_database.py
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

## 📊 Dataset Information

The project currently contains seven structured CSV datasets.

| Dataset | Records |
|---|---:|
| Medical Conditions | 30 |
| Medical Complications | 111 |
| Medicines | 30 |
| Condition-Medicine Mappings | 50 |
| Medicine Safety | 30 |
| Medical Emergencies | 12 |
| Medical Sources | 11 |
| **Total** | **274** |

The datasets provide the initial structured knowledge used by the agent. They are starter educational datasets and require further source verification and clinical review.

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/bhaskarjyotisaha1/Pharma-AI-Agent.git
```

### 2. Navigate to the project folder

```bash
cd Pharma-AI-Agent
```

### 3. Create a virtual environment

```bash
python -m venv AI_agent
```

### 4. Activate the virtual environment

Windows CMD:

```cmd
AI_agent\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure the Groq API key

Create a `.env` file in the project root directory.

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Get your API key from:

https://console.groq.com/

Never upload your actual API key to GitHub.

### 7. Create and populate the database

```bash
python database.py
```

This creates the SQLite database and imports the seven CSV datasets.

### 8. Test the database

```bash
python test_database.py
```

### 9. Run the Pharma AI Agent

```bash
python main.py
```

## 💬 Example Questions

```text
Explain about hypertension and its complications.

Explain about diabetes and its complications.

What are the complications associated with asthma?

Explain chronic kidney disease and its related medicine classes.
```

## 🔄 Future Enhancements

- Improved medical query understanding and condition recognition.
- Medical terminology and synonym matching.
- More comprehensive emergency detection.
- Integration of verified medical documents.
- Retrieval-Augmented Generation (RAG).
- Improved source verification and clinical review.
- Enhanced conversational AI capabilities.
- Web-based user interface.

## ⚠️ Medical Disclaimer

This project is an educational AI prototype and is not a substitute for professional medical advice, diagnosis, or treatment.

It does not provide patient-specific prescriptions or medicine dosages. The current datasets are preliminary and have not undergone complete clinical validation.

Always consult a qualified healthcare professional for medical decisions. Suspected emergencies require immediate professional medical attention.

## 👨‍💻 Developer

**Bhaskar Jyoti Saha**

GitHub: https://github.com/bhaskarjyotisaha1

---

⭐ If you find this project interesting, feel free to explore the repository and follow its development.
