# SDG Supply Chain Project

## 🎯 Overview
This project targets Sustainable Development Goals (SDG) by introducing a highly traceable and transparent supply chain management system. It leverages artificial intelligence to optimize routing and blockchain technologies to ensure the immutability of shipping data.

## 🚀 Key Features
- **Blockchain Verification**: Smart contracts implemented to track the lifecycle of goods from supplier to consumer, guaranteeing authenticity.
- **AI-Driven Logistics**: Machine learning algorithms analyze and predict the most efficient shipping routes, reducing carbon emissions (SDG Goal 13).
- **Decentralized Backend**: Integrates Web3 principles ensuring that no single entity can tamper with the supply chain records.
- **Microservices Architecture**: Discrete folders for AI, Backend, and Blockchain development allowing parallel scaling.

## 🛠️ Technology Stack
- **AI Module**: Python, scikit-learn/TensorFlow
- **Blockchain**: Ethereum Smart Contracts (Solidity), Web3.js
- **Backend API**: Node.js & Express

## 💻 How to Run
This project uses a microservices approach. You will need to start the services independently.

### 1. Smart Contracts
```bash
cd blockchain
npm install
truffle compile && truffle migrate
```

### 2. Backend Orchestrator
```bash
cd backend
npm install
npm start
```

### 3. AI Service
```bash
cd ai
# Ensure your Python environment is active
pip install -r requirements.txt
python main.py
```
