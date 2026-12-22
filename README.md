# SDG Supply Chain Tracker

A supply chain tracker built around UN Sustainable Development Goals 12 (responsible consumption) and 13 (climate action). Shipments are recorded on an Ethereum smart contract with role-based permissions, each one carries a CO2e estimate for its route, and a machine learning model flags shipments that look fraudulent.

![Dashboard: a shipment recorded on chain and a flagged fraud check](docs/dashboard.jpg)

## What it does

- **On-chain tracking:** a Solidity contract records every shipment and an append-only history of who moved it and when.
- **Role-based access:** only a manufacturer can create a shipment. Only a transporter can mark it in transit or delivered, and only a retailer can confirm receipt. Steps can't be skipped or undone, and only the admin can grant roles.
- **Carbon estimate:** CO2e per route and transport mode (road, rail, sea, air), with a side-by-side comparison so the lower-emission option is obvious.
- **Fraud risk:** a Random Forest scores a shipment and explains why it was flagged: impossible transit time, inflated freight charge, or route diversion with extra handoffs.
- **Dashboard:** record shipments, switch between the three role wallets to move them along, view the on-chain history and run fraud checks.

## Fraud model

There is no public labelled freight-fraud dataset, so the model is trained on **synthetic** shipments (`sdg/fraud.py`). Normal shipments get realistic variance per mode, 12% are turned into one of three fraud patterns, and 2% of labels are flipped as noise.

Held-out results (1,200 shipments, 80/20 stratified split):

| Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|
| 0.866 | 0.850 | 0.858 | 0.921 |

The features that matter most are the engineered ratios: freight charge against the typical rate, and declared transit time against the expected time for the route. Full metrics are in `models/metrics.json`. Because the training data is synthetic, these numbers show the pipeline works. They are not a claim about real-world fraud detection.

## Carbon factors

Approximate kg CO2e per tonne-km, in line with published freight averages (GLEC Framework, UK DEFRA): road 0.105, rail 0.028, sea 0.016, air 0.602. Good for comparing modes, not for official carbon accounting.

## Running it

Tested on Python 3.14.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py          # http://localhost:5050
```

On start the app compiles the contract (py-solc-x downloads solc 0.8.24 once), deploys it to an in-process Ethereum test chain, and trains the fraud model if it isn't on disk yet (about 3 seconds). No Ganache or node install is needed. To use a real node with unlocked accounts (e.g. Anvil or Ganache), set `RPC_URL=http://127.0.0.1:8545`.

Retrain the model and print metrics:

```bash
.venv/bin/python -m sdg.fraud
```

## Tests

```bash
.venv/bin/python -m pytest
```

21 tests cover contract permissions (every wrong-role move is rejected), the full lifecycle and history, events, the fraud model's held-out metrics and each fraud pattern, carbon maths, and API error handling (contract rejections return 403, bad input returns 400, unknown shipments return 404).

## Project layout

```
contracts/SupplyChain.sol   smart contract
sdg/chain.py                compile, deploy and call the contract (web3.py)
sdg/fraud.py                synthetic data, training, scoring with reasons
sdg/carbon.py               emissions per mode
app.py                      Flask API
static/index.html           dashboard
tests/                      pytest suite
```
