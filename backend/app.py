from flask import Flask, request, jsonify
from web3 import Web3
import json

app = Flask(__name__)

# Connect to the local Ethereum blockchain
blockchain_url = "http://127.0.0.1:8545"
web3 = Web3(Web3.HTTPProvider(blockchain_url))

# Check connection
if web3.is_connected():
    print("Connected to Ethereum blockchain!")
else:
    print("Failed to connect to Ethereum blockchain!")

# Contract details
contract_address = "0x08f4A2d59791635B72eaB69384020C20d87dFf2a"  # Replace with your deployed contract address
contract_abi = json.loads('''[
    {
      "inputs": [],
      "name": "productCount",
      "outputs": [
        {
          "internalType": "uint256",
          "name": "",
          "type": "uint256"
        }
      ],
      "stateMutability": "view",
      "type": "function",
      "constant": true
    },
    {
      "inputs": [
        {
          "internalType": "uint256",
          "name": "",
          "type": "uint256"
        }
      ],
      "name": "products",
      "outputs": [
        {
          "internalType": "uint256",
          "name": "id",
          "type": "uint256"
        },
        {
          "internalType": "string",
          "name": "name",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "origin",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "destination",
          "type": "string"
        },
        {
          "internalType": "uint256",
          "name": "carbonFootprint",
          "type": "uint256"
        },
        {
          "internalType": "string",
          "name": "status",
          "type": "string"
        }
      ],
      "stateMutability": "view",
      "type": "function",
      "constant": true
    },
    {
      "inputs": [
        {
          "internalType": "string",
          "name": "_name",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "_origin",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "_destination",
          "type": "string"
        },
        {
          "internalType": "uint256",
          "name": "_carbonFootprint",
          "type": "uint256"
        }
      ],
      "name": "addProduct",
      "outputs": [],
      "stateMutability": "nonpayable",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "uint256",
          "name": "_id",
          "type": "uint256"
        }
      ],
      "name": "getProduct",
      "outputs": [
        {
          "components": [
            {
              "internalType": "uint256",
              "name": "id",
              "type": "uint256"
            },
            {
              "internalType": "string",
              "name": "name",
              "type": "string"
            },
            {
              "internalType": "string",
              "name": "origin",
              "type": "string"
            },
            {
              "internalType": "string",
              "name": "destination",
              "type": "string"
            },
            {
              "internalType": "uint256",
              "name": "carbonFootprint",
              "type": "uint256"
            },
            {
              "internalType": "string",
              "name": "status",
              "type": "string"
            }
          ],
          "internalType": "struct SupplyChain.Product",
          "name": "",
          "type": "tuple"
        }
      ],
      "stateMutability": "view",
      "type": "function",
      "constant": true
    },
    {
      "inputs": [
        {
          "internalType": "uint256",
          "name": "_id",
          "type": "uint256"
        },
        {
          "internalType": "string",
          "name": "_newStatus",
          "type": "string"
        }
      ],
      "name": "updateStatus",
      "outputs": [],
      "stateMutability": "nonpayable",
      "type": "function"
    }
  ]''')  # Replace with the ABI from SupplyChain.json

# Load the contract
contract = web3.eth.contract(address=contract_address, abi=contract_abi)

@app.route('/update_status', methods=['POST'])
def update_status():
    try:
        # Parse the request data
        data = request.json
        product_id = int(data.get('product_id'))
        new_status = data.get('new_status')

        # Validate inputs
        if not product_id or not new_status:
            return jsonify({"error": "Invalid input. 'product_id' and 'new_status' are required."}), 400

        # Use the first account to send the transaction (for testing purposes)
        sender_address = web3.eth.accounts[0]

        # Send the transaction to update the status
        tx_hash = contract.functions.updateStatus(product_id, new_status).transact({'from': sender_address})
        receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

        return jsonify({"message": "Status updated successfully!", "transaction_hash": tx_hash.hex()}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    
@app.route('/get_product', methods=['POST'])
def get_product():
    try:
        # Parse the request data
        data = request.json
        product_id = int(data.get('product_id'))

        # Validate input
        if not product_id:
            return jsonify({"error": "Invalid input. 'product_id' is required."}), 400

        # Call the smart contract function to fetch product details
        product = contract.functions.getProduct(product_id).call()

        # Prepare the response
        response = {
            "id": product[0],
            "name": product[1],
            "origin": product[2],
            "destination": product[3],
            "carbon_footprint": product[4],
            "status": product[5]
        }

        return jsonify(response), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/add_product', methods=['POST'])
def add_product():
    try:
        # Parse the request data
        data = request.json
        name = data.get('name')
        origin = data.get('origin')
        destination = data.get('destination')
        carbon_footprint = int(data.get('carbon_footprint'))

        # Validate inputs
        if not all([name, origin, destination, carbon_footprint]):
            return jsonify({"error": "Invalid input. 'name', 'origin', 'destination', and 'carbon_footprint' are required."}), 400

        # Use the first account to send the transaction (for testing purposes)
        sender_address = web3.eth.accounts[0]

        # Send the transaction to add the product
        tx_hash = contract.functions.addProduct(name, origin, destination, carbon_footprint).transact({'from': sender_address})
        receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

        return jsonify({"message": "Product added successfully!", "transaction_hash": tx_hash.hex()}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

from sklearn.ensemble import RandomForestClassifier
import pandas as pd
import numpy as np

# Dummy AI model setup
# Simulated training data
data = pd.DataFrame({
    "transport_time": [10, 15, 20, 25],
    "price": [100, 200, 150, 300],
    "fraud": [0, 1, 0, 1]  # 0 = No Fraud, 1 = Fraud
})
X = data[["transport_time", "price"]]
y = data["fraud"]

# Train the model
model = RandomForestClassifier()
model.fit(X, y)

@app.route('/predict_fraud', methods=['POST'])
def predict_fraud():
    try:
        # Parse the request data
        data = request.json
        transport_time = int(data.get("transport_time"))
        price = int(data.get("price"))

        # Validate inputs
        if not all([transport_time, price]):
            return jsonify({"error": "Invalid input. 'transport_time' and 'price' are required."}), 400

        # Make a prediction
        prediction = model.predict(np.array([[transport_time, price]]))[0]
        result = "Fraud Detected" if prediction == 1 else "No Fraud"

        return jsonify({"result": result}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

if __name__ == "__main__":
    app.run(debug=True)
