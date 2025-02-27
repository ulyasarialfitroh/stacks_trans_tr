import uuid
import random
import time
import logging
from collections import defaultdict

# --- Configuration Constants ---
INITIAL_VALIDATOR_COUNT = 20
SIMULATION_ROUNDS = 50
INITIAL_STAKE = 1000.0
BASE_REWARD = 1.0
PROPOSER_BONUS_FACTOR = 1.5
SLASHING_PENALTY_PERCENTAGE = 0.05  # 5% of stake
UPTIME_THRESHOLD_FOR_REWARDS = 0.8 # Must have >80% uptime in a round to get rewards
PROBABILITY_OF_GOING_OFFLINE = 0.05 # Chance a validator misses an attestation
PROBABILITY_OF_MALICIOUS_BEHAVIOR = 0.01 # Chance a validator gets slashed

# --- Setup Logging ---
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(asctime)s - %(message)s')

class Block:
    """
    Represents a single block in the simulated blockchain.
    A simple data structure to hold block information.
    """
    def __init__(self, height, proposer_id, previous_hash):
        self.height = height
        self.proposer_id = proposer_id
        self.previous_hash = previous_hash
        self.timestamp = time.time()
        self.transactions = [str(uuid.uuid4()) for _ in range(random.randint(5, 50))]
        self.hash = self._calculate_hash()
        self.attestations = set()

    def _calculate_hash(self):
        """Simulates block hash calculation."""
        block_string = f"{self.height}{self.proposer_id}{self.previous_hash}{self.timestamp}"
        return hex(hash(block_string) & 0xffffffffffffffff) # 64-bit hash

    def __repr__(self):
        return f"Block(Height: {self.height}, Proposer: {self.proposer_id[:8]}, Hash: {self.hash})"

class Validator:
    """
    Represents a single validator node in the Proof-of-Stake network.

    Manages its own state, stake, and performance metrics. It can be in one of
    several states: 'ACTIVE', 'JAILED' (temporarily slashed/offline), or 'INACTIVE'.
    """
    VALIDATOR_STATES = ['ACTIVE', 'JAILED', 'INACTIVE']

    def __init__(self, validator_id, initial_stake):
        if initial_stake <= 0:
            raise ValueError("Initial stake must be positive.")
        self.id = validator_id
        self.stake = float(initial_stake)
        self.state = 'ACTIVE'
        self.join_round = 0
        
        # Performance metrics for the current round
        self.proposed_blocks = 0
        self.missed_attestations = 0
        self.total_attestations_assigned = 0

    @property
    def uptime_score(self):
        """Calculates the uptime score based on successful attestations."""
        if self.total_attestations_assigned == 0:
            return 1.0  # Perfect score if not assigned any work
        return 1.0 - (self.missed_attestations / self.total_attestations_assigned)

    def add_stake(self, amount):
        """Increases the validator's stake."""
        if amount <= 0:
            logging.warning(f"Validator {self.id[:8]}: Attempted to add non-positive stake.")
            return
        self.stake += amount
        logging.debug(f"Validator {self.id[:8]}: Added {amount} stake. New total: {self.stake:.2f}")

    def slash(self, penalty_percentage):
        """Reduces the validator's stake as a penalty and jails them."""
        slashed_amount = self.stake * penalty_percentage
        self.stake -= slashed_amount
        self.state = 'JAILED'
        logging.warning(f"SLASHED: Validator {self.id[:8]} was slashed! Penalty: {slashed_amount:.2f}. New Stake: {self.stake:.2f}. STATE: JAILED.")
        if self.stake <= 0:
            self.state = 'INACTIVE'
            logging.error(f"Validator {self.id[:8]} has been kicked out due to zero stake.")

    def reset_round_metrics(self):
        """Resets performance counters for a new round/epoch."""
        self.proposed_blocks = 0
        self.missed_attestations = 0
        self.total_attestations_assigned = 0
    
    def can_participate(self):
        """Checks if the validator is in a state to participate in consensus."""
        return self.state == 'ACTIVE'

    def __repr__(self):
        return f"Validator(ID: {self.id[:8]}, Stake: {self.stake:.2f}, State: {self.state}, Uptime: {self.uptime_score:.2%})"


class PoSNetworkSimulator:
    """
    Orchestrates the entire Proof-of-Stake simulation.

    Manages the set of validators, the blockchain state, and the progression of
    time in rounds. It handles proposer selection, block validation, reward
    distribution, and slashing events.
    """
    def __init__(self):
        self.validators = {}
        self.blockchain = []
        self.current_round = 0
        self.total_staked = 0.0
        # Genesis block
        genesis_block = Block(height=0, proposer_id='GENESIS', previous_hash='0'*64)
        self.blockchain.append(genesis_block)
        logging.info("PoS Network Simulator Initialized.")
        logging.info(f"Created {genesis_block}")

    def add_validator(self, validator):
        """Adds a new validator to the network."""
        if validator.id in self.validators:
            logging.error(f"Validator with ID {validator.id} already exists.")
            return
        self.validators[validator.id] = validator
        self.total_staked += validator.stake
        validator.join_round = self.current_round
        logging.info(f"New Validator Joined: {validator}")

    def _select_proposer(self):
        """
        Selects a block proposer for the current round using stake-weighted random selection.
        Only active validators are eligible.
        """
        active_validators = [v for v in self.validators.values() if v.can_participate() and v.stake > 0]
        if not active_validators:
            return None # Edge case: No active validators available
        
        stakes = [v.stake for v in active_validators]
        total_active_stake = sum(stakes)

        # Weighted random selection
        chosen_validator = random.choices(active_validators, weights=stakes, k=1)[0]
        return chosen_validator

    def run_simulation_round(self):
        """Simulates a single round of network activity."""
        self.current_round += 1
        logging.info(f"\n{'='*20} STARTING ROUND {self.current_round} {'='*20}")

        # 1. Reset metrics and check for jailed validators to reactivate
        for validator in self.validators.values():
            validator.reset_round_metrics()
            if validator.state == 'JAILED' and random.random() > 0.5: # 50% chance to be un-jailed per round
                validator.state = 'ACTIVE'
                logging.info(f"Validator {validator.id[:8]} has been un-jailed and is now ACTIVE.")

        # 2. Select a Block Proposer
        proposer = self._select_proposer()
        if not proposer:
            logging.critical(f"ROUND {self.current_round}: No active validators to propose a block. Simulation cannot continue.")
            return False
        
        logging.info(f"Round {self.current_round}: Proposer selected: {proposer.id[:8]} with stake {proposer.stake:.2f}")
        proposer.proposed_blocks += 1

        # 3. Propose a new block
        previous_block = self.blockchain[-1]
        new_block = Block(height=self.current_round, proposer_id=proposer.id, previous_hash=previous_block.hash)
        logging.info(f"Round {self.current_round}: {proposer.id[:8]} proposed {new_block}")

        # 4. Simulate Attestations from other validators
        attesting_validators = [v for v in self.validators.values() if v.id != proposer.id and v.can_participate()]
        successful_attestations = 0
        for attestor in attesting_validators:
            attestor.total_attestations_assigned += 1
            # Simulate potential downtime or malicious behavior
            if random.random() < PROBABILITY_OF_GOING_OFFLINE:
                attestor.missed_attestations += 1
                logging.warning(f"Validator {attestor.id[:8]} went offline and missed attestation.")
            elif random.random() < PROBABILITY_OF_MALICIOUS_BEHAVIOR:
                # This validator will be slashed instead of rewarded
                attestor.slash(SLASHING_PENALTY_PERCENTAGE)
                continue
            else:
                # Successful attestation
                new_block.attestations.add(attestor.id)
                successful_attestations += 1
        
        logging.info(f"Round {self.current_round}: Block received {successful_attestations}/{len(attesting_validators)} attestations.")
        self.blockchain.append(new_block)

        # 5. Distribute Rewards
        self._distribute_rewards(proposer, new_block.attestations)
        
        logging.info(f"{'='*20} END OF ROUND {self.current_round} {'='*20}")
        return True

    def _distribute_rewards(self, proposer, successful_attestors):
        """Distributes rewards to the proposer and successful attestors."""
        logging.info("--- Distributing Rewards ---")
        
        # Reward the proposer
        proposer_reward = BASE_REWARD * PROPOSER_BONUS_FACTOR
        proposer.add_stake(proposer_reward)
        logging.info(f"Proposer {proposer.id[:8]} rewarded {proposer_reward:.2f}. New Stake: {proposer.stake:.2f}")

        # Reward the attestors
        for validator_id in successful_attestors:
            attestor = self.validators[validator_id]
            if attestor.uptime_score >= UPTIME_THRESHOLD_FOR_REWARDS:
                attestor_reward = BASE_REWARD * (attestor.stake / self.total_staked) # Reward proportional to stake
                attestor.add_stake(attestor_reward)
            else:
                logging.warning(f"Validator {attestor.id[:8]} received no reward due to low uptime ({attestor.uptime_score:.2%}).")

        # Update total staked amount
        self.total_staked = sum(v.stake for v in self.validators.values()) 

    def print_final_summary(self):
        """Prints a summary of the network state at the end of the simulation."""
        print("\n" + "*"*25 + " SIMULATION FINAL SUMMARY " + "*"*25)
        print(f"Total Rounds Simulated: {self.current_round}")
        print(f"Total Blocks in Chain: {len(self.blockchain)}")
        print(f"Total Validators: {len(self.validators)}")
        print(f"Total Staked Capital: {self.total_staked:.2f}")
        print("\n--- Final Validator States ---")
        sorted_validators = sorted(self.validators.values(), key=lambda v: v.stake, reverse=True)
        for validator in sorted_validators:
            print(validator)
        print("*"*75 + "\n")


def main():
    """Main function to set up and run the simulation."""
    simulator = PoSNetworkSimulator()

    # Initialize validators
    for _ in range(INITIAL_VALIDATOR_COUNT):
        validator_id = f"validator_{uuid.uuid4().hex}"
        # Add some variance to initial stake
        stake = INITIAL_STAKE * random.uniform(0.8, 1.2)
        validator = Validator(validator_id=validator_id, initial_stake=stake)
        simulator.add_validator(validator)

    # Run the simulation for a number of rounds
    for i in range(SIMULATION_ROUNDS):
        if not simulator.run_simulation_round():
            break # Stop if simulation cannot proceed
        time.sleep(0.1) # Pause to make logs readable

    # Print final results
    simulator.print_final_summary()

if __name__ == "__main__":
    main()
