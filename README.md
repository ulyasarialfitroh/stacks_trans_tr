# stacks_trans_tr: A Proof-of-Stake Validator Node Simulator

This repository contains a Python-based simulation of a Proof-of-Stake (PoS) blockchain network. It is designed to model the key behaviors and interactions of validator nodes, providing a high-level, architectural view of a decentralized consensus mechanism.

The script simulates the lifecycle of validators, including staking, block proposal, attestation, reward distribution, and penalties (slashing).

## Concept

In a Proof-of-Stake network, participants known as "validators" lock up capital (their "stake") in the network. In return, they get the right to participate in the consensus process, which involves proposing and validating new blocks of transactions.

This simulator models the core economic incentives and penalties that keep a PoS network secure and operational:

- **Staking:** Validators must have a stake in the network. The size of their stake often correlates with their chances of being selected to propose a block and the size of their rewards.
- **Block Proposal:** In each round (or "slot"), one validator is chosen to create and broadcast a new block.
- **Attestation:** Other validators check the proposed block's validity and "attest" to it. Widespread attestation is required for a block to be finalized.
- **Rewards:** Validators who perform their duties correctly (proposing valid blocks, attesting promptly) receive rewards, typically in the form of new tokens, which are added to their stake.
- **Slashing:** Validators who act maliciously (e.g., proposing multiple different blocks for the same slot) or are consistently offline are penalized. A portion of their stake is destroyed (slashed), and they may be temporarily or permanently removed from the active validator set.

This project simulates these dynamics to observe how the network and the wealth distribution among validators evolve over time.

## Code Architecture

The simulation is built around three main classes, reflecting a clear separation of concerns:

1.  **`Validator`**
    - **Responsibility:** Represents an individual validator node.
    - **Attributes:** `id`, `stake`, `state` ('ACTIVE', 'JAILED', 'INACTIVE'), and performance metrics like `uptime_score`.
    - **Methods:** Manages its own stake (`add_stake`, `slash`), resets its metrics each round, and checks if it's able to participate.

2.  **`Block`**
    - **Responsibility:** A simple data structure representing a block in the blockchain.
    - **Attributes:** `height`, `proposer_id`, `timestamp`, `hash`, `previous_hash`, and a set of `attestations` from other validators.

3.  **`PoSNetworkSimulator`**
    - **Responsibility:** The main orchestrator of the entire simulation. It acts as the "network" itself.
    - **Attributes:** Manages a dictionary of all `Validator` objects and the `blockchain` (a list of `Block` objects).
    - **Methods:** 
        - `run_simulation_round()`: The core loop that executes one round of consensus.
        - `_select_proposer()`: Implements a stake-weighted random selection algorithm to choose the next block proposer.
        - `_distribute_rewards()`: Calculates and distributes rewards to the proposer and active attestors.
        - `add_validator()`: Adds new validators to the network.
        - `print_final_summary()`: Displays the final state of the network after the simulation ends.

```
+-----------------------+
| PoSNetworkSimulator   |
|-----------------------|
| - validators: {id: Validator}
| - blockchain: [Block]
|-----------------------|
| + run_simulation_round() |
| + _select_proposer()   |
| + _distribute_rewards()|
+-----------+-----------+
            | 1..*
            | manages
+-----------V-----------+
| Validator             |
|-----------------------|
| - id: string          |
| - stake: float        |
| - state: string       |
|-----------------------|
| + slash()             |
| + add_stake()         |
+-----------------------+
```

## How it Works

The simulation proceeds through a series of discrete rounds:

1.  **Initialization:** The `PoSNetworkSimulator` is created, and a set number of `Validator` objects are instantiated, each with a randomized initial stake. A genesis block is created to start the chain.

2.  **Round Execution:** The simulation iterates for a configured number of rounds. In each round:
    a. **State Update:** The simulator checks the status of all validators. `JAILED` validators have a chance to become `ACTIVE` again.
    b. **Proposer Selection:** A single `Validator` is chosen to propose the next block. The probability of being chosen is proportional to the validator's stake relative to the total stake of all active validators.
    c. **Block Proposal & Attestation:** The chosen validator creates a new `Block`. All other active validators then attempt to attest to this block. 
    d. **Event Simulation:** During attestation, there is a small, configurable probability that a validator will either go offline (missing the attestation) or behave maliciously (triggering a slashing event).
    e. **Reward & Penalty Distribution:**
        - The block proposer receives a bonus reward.
        - Validators who successfully attested receive a base reward, scaled by their stake.
        - Validators who were slashed lose a percentage of their stake and are moved to the `JAILED` state.
        - Validators with poor uptime may not receive rewards.
    f. **State Finalization:** The new block is added to the blockchain, and all validator stakes are updated.

3.  **Final Summary:** After all rounds are complete, a final report is printed, showing the final state, stake, and performance of each validator, sorted by their wealth.

## Usage Example

1.  **Prerequisites:** Ensure you have Python 3.6+ installed.

2.  **Installation:** Clone the repository and install the dependencies.

    ```bash
    git clone https://github.com/user/stacks_trans_tr.git
    cd stacks_trans_tr
    pip install -r requirements.txt
    ```

3.  **Running the Script:** Execute the main script from your terminal.

    ```bash
    python script.py
    ```

4.  **Expected Output:** The script will log the events of each round to the console. A final summary will be printed at the end.

    ```
    [INFO] 2023-10-27 10:30:00,123 - PoS Network Simulator Initialized.
    [INFO] 2023-10-27 10:30:00,123 - Created Block(Height: 0, Proposer: GENESIS, Hash: 0x...)
    [INFO] 2023-10-27 10:30:00,124 - New Validator Joined: Validator(ID: validator_..., Stake: 950.00, State: ACTIVE, Uptime: 100.00%)
    ...
    ==================== STARTING ROUND 1 ====================
    [INFO] 2023-10-27 10:30:00,225 - Round 1: Proposer selected: validator_... with stake 1150.25
    [INFO] 2023-10-27 10:30:00,226 - Round 1: validator_... proposed Block(Height: 1, Proposer: validator_..., Hash: 0x...)
    [WARNING] 2023-10-27 10:30:00,227 - Validator validator_... went offline and missed attestation.
    [INFO] 2023-10-27 10:30:00,228 - Round 1: Block received 18/19 attestations.
    [INFO] 2023-10-27 10:30:00,229 - --- Distributing Rewards ---
    [INFO] 2023-10-27 10:30:00,230 - Proposer validator_... rewarded 1.50. New Stake: 1151.75
    ...
    ==================== END OF ROUND 1 ====================
    ...
    
    ************************* SIMULATION FINAL SUMMARY *************************
    Total Rounds Simulated: 50
    Total Blocks in Chain: 51
    Total Validators: 20
    Total Staked Capital: 20560.78
    
    --- Final Validator States ---
    Validator(ID: validator_..., Stake: 1250.45, State: ACTIVE, Uptime: 100.00%)
    Validator(ID: validator_..., Stake: 1235.11, State: ACTIVE, Uptime: 98.00%)
    ...
    Validator(ID: validator_..., Stake: 850.33, State: JAILED, Uptime: 90.00%)
    ***************************************************************************
    ```

### Configuration

You can tweak the simulation parameters by changing the constants at the top of the `script.py` file, such as `INITIAL_VALIDATOR_COUNT`, `SIMULATION_ROUNDS`, and the probabilities of various events.