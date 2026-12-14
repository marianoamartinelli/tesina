# ![Monero logo](https://www.getmonero.org/press-kit/logos/monero-logo-symbol-on-white-480.png)
![Monero logo](https://www.getmonero.org/press-kit/logos/monero-logo-symbol-on-white-480.png)

This book aims to document the Monero protocol. Currently, work is being done to document Monero's consensus rules.

This being completed as a part of [Cuprate](https://github.com/Cuprate/cuprate), the Rust Monero node.

# Consensus Rules
Consensus Rules

This chapter contains all of Monero's consensus rules, from genesis to now. Some rules
are complex so have been split into their own chapter.

Rules that are not bound to consensus (relay rules) are not included here. Also, we have not documented "rules" which are enforced by
(de)serialization, for example it's impossible to have a ringCT signature in a version 1 transaction, rules that are unclear if they
can be omitted or not should _always_ be included.

## Index
Index

1. [The Genesis Block](./consensus_rules/genesis_block.md)
2. [Hard Forks](./consensus_rules/hardforks.md)
3. [Blocks](./consensus_rules/blocks.md)
4. [Transactions](./consensus_rules/transactions.md)

## Definitions
Definitions

Canonically Encoded Scalar:
an Ed25519 scalar which is fully reduced mod l, where \\(l = 2^{252} + 27742317777372353535851937790883648493 \\).

Canonically Encoded Point:
an Ed25519 point which is not the negative identity and with y coordinate fully reduced mod p, where \\(p = 2^{255} - 19 \\).

Prime Order Point:
a point in the prime subgroup.

PoW Hash:
the hash calculated from the block hashing blob by using the active proof of work function.

Block Hash:
the keccak hash of the block hashing blob, this is a slightly different hashing blob than the one used to calculate the `PoW Hash`.

Transaction Blob:
the raw bytes of a serialized transaction.

Block Blob:
the raw bytes of a serialized block.

Chain Height:
the amount of blocks in the chain, this is different to the height of the top block as
blocks start counting at 0.

Ring (transactions inputs):
the group of potential outputs of which one is the true spend.

Decoys (transactions inputs):
the fake outputs used to hide the true spend, the length of this is equal to one minus the `Rings` length.

MixIns (transactions inputs):
another term for `Decoys`

# Genesis
Genesis

Monero has a hardcoded genesis block that gets added to the blockchain on the first run of the daemon[^first-run]. The contents of this block
are different depending on the network.

For all networks the timestamp is set to 0, the major and minor version of the block are set to `CURRENT_BLOCK_MAJOR_VERSION` and
`CURRENT_BLOCK_MINOR_VERSION`[^version-set]. These two constants are set to 1 and 0 respectively[^version-defined]. The transaction
field is empty, and the previous block hash is not set so that field is zeroed.

## Mainnet
Mainnet

The nonce is set to 10,000 and the miner transaction is set to:
`013c01ff0001ffffffffffff03029b2e4c0281c0b02e7c53291a94d1d0cbff8883f8024f5142ee494ffbbd08807121017767aafcde9be00dcfd098715ebcf7f410daebc582fda69d24a28e9d0bc890d1`
[^mainnet-params]

The mainnet genesis block will hash to: `418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3`.

The final block:

```json
{
    header: {
        major_version: 1,
        minor_version: 0,
        timestamp: 0,
        previous: [0; 32],
        nonce: 10000
        },
    miner_tx: "013c01ff0001ffffffffffff03029b2e4c0281c0b02e7c53291a94d1d0cbff8883f8024f5142ee494ffbbd08807121017767aafcde9be00dcfd098715ebcf7f410daebc582fda69d24a28e9d0bc890d1",
    txs: [],
}
```

## Testnet
Testnet

The nonce is set to 10,001 and the miner transaction is set to the same as mainnet[^testnet-params]

The testnet genesis block will hash to `48ca7cd3c8de5b6a4d53d2861fbdaedca141553559f9be9520068053cda8430b`.

The final block:

```json
{
    header: {
        major_version: 1,
        minor_version: 0,
        timestamp: 0,
        previous: [0; 32],
        nonce: 10001
        },
    miner_tx: "013c01ff0001ffffffffffff03029b2e4c0281c0b02e7c53291a94d1d0cbff8883f8024f5142ee494ffbbd08807121017767aafcde9be00dcfd098715ebcf7f410daebc582fda69d24a28e9d0bc890d1",
    txs: [],
}
```

## Stagenet
Stagenet

The nonce is set to 10,002 and the miner transaction is set to:
`013c01ff0001ffffffffffff0302df5d56da0c7d643ddd1ce61901c7bdc5fb1738bfe39fbe69c28a3a7032729c0f2101168d0c4ca86fb55a4cf6a36d31431be1c53a3bd7411bb24e8832410289fa6f3b`
[^stagenet-params].

The stagenet genesis block will hash to `76ee3cc98646292206cd3e86f74d88b4dcc1d937088645e9b0cbca84b7ce74eb`.

The final block:

```json
{
    header: {
        major_version: 1,
        minor_version: 0,
        timestamp: 0,
        previous: [0; 32],
        nonce: 10002
        },
    miner_tx: "013c01ff0001ffffffffffff0302df5d56da0c7d643ddd1ce61901c7bdc5fb1738bfe39fbe69c28a3a7032729c0f2101168d0c4ca86fb55a4cf6a36d31431be1c53a3bd7411bb24e8832410289fa6f3b",
    txs: [],
}
```

---

[^first-run]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L340>

[^version-set]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/cryptonote_tx_utils.cpp#L663-L665>

[^version-defined]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_config.h#L45-L46>

[^mainnet-params]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_config.h#L231-L232>

[^testnet-params]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_config.h#L272-L273>

[^stagenet-params]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_config.h#L287-L288>

# Hard Forks
Hard Forks

Monero makes use of hard-forks to update its protocol. Although it has never been used, Monero has a system in its codebase to
allow voting for activation of a hard-fork[^hardfork-class]. It works by using the blocks `minor version` field as a voting field,
when enough blocks vote for a hard fork the fork is activated.

Because Monero has never used hard fork voting, you don't _need_ to implement it but as it's included in the codebase, an explanation
is included here.

## Blocks version and vote
Blocks version and vote

Monero uses the block's `major version` field as an indicator of hard-fork and the `minor version` field as an indicator of the blocks
vote. A minor version of 0 is treated as a vote for 1 as legacy blocks use to just set this field to 0[^minor-v-0].

The block's vote must be greater than or equal to the version, a vote higher than the maximum known hard-fork is interpreted
as a vote for the latest hard-fork[^minor-v-too-large]. So if a block is at V2 then the vote must be V2 or higher.

## Accepting a fork
Accepting a fork

When a hard-fork is added to Monero's protocol it must specify a `threshold`, a number between 0 and 100, this is the proportion of
blocks in the window that must vote for this fork (or a later one) for it to activate. For all current forks the threshold is 0 meaning
that no votes are needed for the fork to activate.

Monero keeps track of a week (10,080 blocks) worth of votes[^window-size], when a new block is added Monero works backwards through the
list of hard-forks (latest to oldest) tallying the votes and checking if the number of votes is bigger than the amount needed[^accepting-hfs],
votes for later hardforks are also votes for previous hard-forks. The amount needed is calculated:

\\( amountNeeded = \frac{windowSize * threshold + 99}{100} \\)

If the amount of votes is greater than or equal to the amount needed and the current blockchain height is greater than or equal to the hard-fork
height the HF is activated[^accepting-hfs].

## Mainnet Hard-Forks [^mainnet-hfs] {#Mainnet-Hard-Forks}
Mainnet Hard-Forks [^mainnet-hfs] {#Mainnet-Hard-Forks}

| Version | Height      | Threshold | Finalized (timestamp)    |
| ------- | ----------- | --------- | ------------------------ |
| 1       | 0[^v1-at-0] | 0         | Jul 04 2012 (1341378000) |
| 2       | 1009827     | 0         | Sep 20 2015 (1442763710) |
| 3       | 1141317     | 0         | Mar 21 2016 (1458558528) |
| 4       | 1220516     | 0         | Jan 05 2017 (1483574400) |
| 5       | 1288616     | 0         | Mar 14 2017 (1489520158) |
| 6       | 1400000     | 0         | Aug 18 2017 (1503046577) |
| 7       | 1546000     | 0         | Mar 17 2018 (1521303150) |
| 8       | 1685555     | 0         | Sep 02 2018 (1535889547) |
| 9       | 1686275     | 0         | Sep 02 2018 (1535889548) |
| 10      | 1788000     | 0         | Feb 10 2019 (1549792439) |
| 11      | 1788720     | 0         | Feb 15 2019 (1550225678) |
| 12      | 1978433     | 0         | Oct 18 2019 (1571419280) |
| 13      | 2210000     | 0         | Aug 23 2020 (1598180817) |
| 14      | 2210720     | 0         | Aug 24 2020 (1598180818) |
| 15      | 2688888     | 0         | Jun 30 2022 (1656629117) |
| 16      | 2689608     | 0         | Jun 30 2022 (1656629118) |

## Testnet Hard-Forks [^testnet-hfs] {#Testnet-Hard-Forks}
Testnet Hard-Forks [^testnet-hfs] {#Testnet-Hard-Forks}

| Version | Height      | Threshold | Finalized (timestamp)                |
| ------- | ----------- | --------- | ------------------------------------ |
| 1       | 0[^v1-at-0] | 0         | Jul 04 2012 (1341378000)             |
| 2       | 624634      | 0         | Oct 20 2015 (1445355000)             |
| 3       | 800500      | 0         | Aug 28 2016 (1472415034)             |
| 4       | 801219      | 0         | Aug 28 2016 (1472415035)             |
| 5       | 802660      | 0         | Aug 28 2016 (1472415036 + 86400*180) |
| 6       | 971400      | 0         | Aug 02 2017 (1501709789)             |
| 7       | 1057027     | 0         | Dec 02 2017 (1512211236)             |
| 8       | 1057058     | 0         | Aug 02 2018 (1533211200)             |
| 9       | 1057778     | 0         | Aug 03 2018 (1533297600)             |
| 10      | 1154318     | 0         | Feb 14 2019 (1550153694)             |
| 11      | 1155038     | 0         | Feb 15 2019 (1550225678)             |
| 12      | 1308737     | 0         | Sep 27 2019 (1569582000)             |
| 13      | 1543939     | 0         | Sep 02 2020 (1599069376)             |
| 14      | 1544659     | 0         | Sep 02 2020 (1599069377)             |
| 15      | 1982800     | 0         | May 16 2022 (1652727000)             |
| 16      | 1983520     | 0         | May 17 2022 (1652813400)             |

## Stagenet Hard-Forks [^stagenet-hfs] {#Stagenet-Hard-Forks}
Stagenet Hard-Forks [^stagenet-hfs] {#Stagenet-Hard-Forks}

| Version | Height      | Threshold | Finalized (timestamp)    |
| ------- | ----------- | --------- | ------------------------ |
| 1       | 0[^v1-at-0] | 0         | Jul 04 2012 (1341378000) |
| 2       | 32000       | 0         | Mar 14 2018 (1521000000) |
| 3       | 33000       | 0         | Mar 15 2018 (1521120000) |
| 4       | 34000       | 0         | Mar 16 2018 (1521240000) |
| 5       | 35000       | 0         | Mar 18 2018 (1521360000) |
| 6       | 36000       | 0         | Mar 19 2018 (1521480000) |
| 7       | 37000       | 0         | Mar 21 2018 (1521600000) |
| 8       | 176456      | 0         | Sep 24 2018 (1537821770) |
| 9       | 177176      | 0         | Sep 24 2018 (1537821771) |
| 10      | 269000      | 0         | Feb 14 2019 (1550153694) |
| 11      | 269720      | 0         | Feb 15 2019 (1550225678) |
| 12      | 454721      | 0         | Oct 18 2019 (1571419280) |
| 13      | 675405      | 0         | Aug 23 2020 (1598180817) |
| 14      | 676125      | 0         | Aug 23 2020 (1598180818) |
| 15      | 1151000     | 0         | Jun 30 2022 (1656629117) |
| 16      | 1151720     | 0         | Jun 30 2022 (1656629118) |

---

[^hardfork-class]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/hardfork.h>

[^minor-v-0]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/hardfork.cpp#L47>

[^minor-v-too-large]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/hardfork.cpp#L99>

[^window-size]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/hardfork.h#L51>

[^accepting-hfs]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/hardfork.cpp#L311>

[^mainnet-hfs]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/hardforks/hardforks.cpp#L34>

[^v1-at-0]: Monero C++ sets this to 1 even though the [genesis block](genesis_block.md) has a major version of 1.

[^testnet-hfs]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/hardforks/hardforks.cpp#L80>

[^stagenet-hfs]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/hardforks/hardforks.cpp#L107>

# Blocks
Blocks

## Introduction
Introduction

This chapter contains all the rules that apply to a block. Miner transactions are included in this section as the rules that apply to them
are different to normal transactions.

## Index
Index

1. [Block Rules](./blocks.md#block-rules)
2. [Difficulty](./blocks/difficulty.md)
3. [Weights](./blocks/weights.md)
4. [Block Reward](./blocks/reward.md)
5. [Miner Transaction](./blocks/miner_tx.md)

## Block Rules
Block Rules

### Block Weight And Size
Block Weight And Size

The `block blob` must not be bigger than (2 * the [effective median weight](./blocks/weights.md#effective-median-weight) + 100)[^block-size-check].

The [block weight](./blocks/weights.md#block-weights) must not be more than 2 *
[the median weight for coinbase checks](./blocks/weights.md#median-weight-for-coinbase-checks)[^block-weight-limit].

### Amount Of Transactions
Amount Of Transactions

The amount of transactions in a block (including the miner transaction) must be less than `0x10000000`[^max-amount-of-txs].

### No Duplicate Transactions
No Duplicate Transactions

There must be no duplicate transactions in the block or the blockchain[^no-duplicate-txs].

### Key Images
Key Images

There must be no duplicate key images in the block[^no-duplicate-ki], or the whole chain.

### Previous ID
Previous ID

The blocks `prev_id` must equal the `block hash` of the last block[^prev_id].

### PoW Function
PoW Function

The proof of work function used depends on the hard-fork[^pow-func]:

| hard-fork  | PoW function   |
|------------|----------------|
| 1 to 6     | CryptoNight v0 |
| 7          | CryptoNight v1 |
| 8 to 9     | CryptoNight v2 |
| 10 to 11   | CryptoNight R  |
| 12 onwards | RandomX        |

> For block 202612 always return the same PoW hash, no matter the network[^202612-pow-hash].
>
> PoW hash: `84f64766475d51837ac9efbef1926486e58563c95a19fef4aec3254f03000000`

### Checking PoW Hash
Checking PoW Hash

See [checking PoW in the difficulty chapter](./blocks/difficulty.md#checking-a-blocks-proof-of-work).

### RandomX Seed
RandomX Seed

The RandomX seed, which is used to set up the dataset, is a previous block hash in the blockchain.

The seed height is 0 if the current height is below or equal to \\( 2048 + 64 \\) otherwise is got by:

\\( seedHeight = (height - 64 - 1) \land \lnot(2048 - 1) \\)

with \\( \land \\) being a bit-and and \\( \lnot \\) being a bit-not.

You then get the block hash at `seedHeight` which is then the RandomX seed.[^rx-seed]

### Version And Vote
Version And Vote

The block's major version must equal to the current hard-fork and the vote must be greater than or equal to the current
hard-fork[^version-vote].

> Vote is not always the same as the minor version, see [here](./hardforks.md#blocks-version-and-vote).

### Timestamp
Timestamp

The block's timestamp must not be more than the current UNIX time + 2 hours[^timestamp-upper-limit] and the timestamp
must not be less than
the median timestamp over the last 60 blocks[^timestamp-lower-limit], if there are less than 60 blocks in the chain then
this lower limit is ignored.

---

[^block-size-check]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_core/cryptonote_core.cpp#L1684>

[^block-weight-limit]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1418-L1428> && <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_basic_impl.cpp#L107>

[^max-amount-of-txs]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/crypto/tree-hash.c#L55>

[^no-duplicate-txs]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L5267> && <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_core/blockchain.cpp#L4319>

[^no-duplicate-ki]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L5281>

[^prev_id]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4150>

[^pow-func]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_core/cryptonote_tx_utils.cpp#L689-L704>

[^202612-pow-hash]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_core/cryptonote_tx_utils.cpp#L683>

[^rx-seed]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/crypto/rx-slow-hash.c#L179-L186>

[^version-vote]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/hardfork.cpp#L109>

[^timestamp-upper-limit]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4064>

[^timestamp-lower-limit]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4045>

# Difficulty
Difficulty

Difficulty is a measure used to keep block production at a constant rate, it is the average amount of hashes before a solution
is found.

## Checking A Block's Proof Of Work
Checking A Block's Proof Of Work

To check a block's `PoW hash` you interpret the hash as a little endian integer and multiply it by the difficulty, if the result
does not overflow the hash is valid[^check-pow]:

\\(Hash * difficulty <= MAXu256 \\)

## Calculating Difficulty
Calculating Difficulty

To calculate difficulty, Monero keeps a window of the last 735[^diff-blocks-count] timestamps and cumulative difficulties,
if there are not enough blocks, then you just use as many as possible.

> The genesis block is skipped for these calculations[^skip-genesis] so should not be included in the timestamp / CD list, but it is
> included in the cumulative difficulty of the chain.

If the amount of blocks is less than or equal to 1 then 1 is returned as the difficulty[^amt-blocks-1].

The timestamps and cumulative difficulties are then shortened to 720[^diff-window] blocks so that calculations lag 15 blocks behind
the chain.

The timestamps are then sorted, in ascending order. We now need to get a time span value to do this we first remove the outliers:

If the number of timestamps is less than or equal to the amount of blocks we are accounting for (600: 720 - 2 * 60) then the lower
is set to 0 and the upper is set to the length of timestamps. Otherwise, if we have enough timestamps, the lower and upper is calculated
by[^calculating-lower-upper]:

\\(lower = \frac{len(timestamps) - 600+1}{2} \\)

\\(upper = lower + 600 \\)

We then get the timestamp at position `lower` and take this away from the timestamp at position `upper -1` to get `timeSpan`.
If `timeSpan` is 0 we set it to 1[^timespan0].

We also get the cumulative difficulty at position `lower` and take this away from the cumulative difficulty at position `upper -1` to get `totalWork`.

The next difficulty is then calculated by[^final-diff-cal]:

\\(difficulty = \frac{totalWork * targetSeconds + timeSpan -1}{timeSpan} \\)

## Target Seconds
Target Seconds

For hard-fork v1 the target seconds is 60, so one block a minute. For hard-fork 2 onwards block time is 120[^target-block-time].

---

[^check-pow]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_basic/difficulty.cpp#L196>

[^diff-blocks-count]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_config.h#L84>

[^skip-genesis]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_core/blockchain.cpp#L849C40-L849C65>

[^amt-blocks-1]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_basic/difficulty.cpp#L214>

[^diff-window]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_config.h#L81> && <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_basic/difficulty.cpp#L205>

[^calculating-lower-upper]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_basic/difficulty.cpp#L222>

[^timespan0]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_basic/difficulty.cpp#L231>

[^final-diff-cal]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_basic/difficulty.cpp#L236>

[^target-block-time]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L5512>

# Block Weights
Block Weights

Monero's blockchain, unlike other blockchains, has dynamic block sizes which means blocks expand to handle demand.
However, Monero does not allow unrestricted block growth, miners will face a penalty for expanding blocks and miners
are restricted by how much they can expand a block.

## Index
Index

1. [Penalty Free Zone](weights.md#penalty-free-zone)
2. [Blocks Weight](#blocks-weight)
3. [Long Term Block Weight](#long-term-block-weight)
4. [Effective Median Weight](#effective-median-weight)
5. [Median Weight For Coinbase Checks](#median-weight-for-coinbase-checks)

## Penalty Free Zone
Penalty Free Zone

Monero sets a minimum max block weight so that miners don't get punished for expanding small blocks.

For hf 1 this is 20000 bytes, for hf 2-4 this is 60000 and from 5 onwards this is 300000 bytes[^minimum-max-weight].

## Blocks Weight
Blocks Weight

A blocks weight is the sum of all the transactions weights in a block, including the miner transaction. The block header
and transaction hashes are not included[^calculating-bw].

## Long Term Block Weight
Long Term Block Weight

The block's long term weight is the block's weight adjusted with previous block's weights.

### Calculating A Blocks Long Term Weight
Calculating A Blocks Long Term Weight

Up until hard-fork 10, the blocks long term weight is just the block's weight[^pre-hf-10-long-weight].

From hard-fork 10 onwards we first get the median long term weight over the last 100,000 blocks, if this is less than
the [penalty free zone](#penalty-free-zone) then set the median long term weight to this instead[^ltw-median].

Now we need to set a shot term constraint and adjusted block weight, the way we do this is different depending on the hard-fork.

From hard-fork 10 to 14[^hf-10-14-stc]:

\\(adjustedBlockWeight = blockWeight\\)

\\(shortTermConstraint = medianLongTermWeight * 1.4\\)

From 15 onwards[^hf-15-adjustments]:

\\(adjustedBlockWeight = max(blockWeight, \frac{medianLongTermWeight}{1.7})\\)

\\(shortTermConstraint = medianLongTermWeight * 1.7\\)

Now the long term weight is defined as `min(adjustedBlockWeight, shortTermConstraint)`[^long-term-weight].

## Effective Median Weight
Effective Median Weight

The effective median weight is used to calculate block reward and to limit block size.

### Calculating Effective Median Weight
Calculating Effective Median Weight

For any hard-fork the minimum this can be is the [penalty free zone](#penalty-free-zone)[^minimum-effective-median].

Up until hard-fork 10, this is done by just getting the median **block weight** over the last 100 blocks[^pre-hf-10-effective-median], if
there are less than 100 blocks just get the median over all the blocks.

For hf 10 onwards, we first get the median **long term weight** over the last 100,000 blocks[^hf-10+-effective-median-step-1], if this median
is less than the hf 5 [penalty free zone](#penalty-free-zone) set the median to that, this is the long term median.

Now get the median **block weight** over the last 100 blocks, this is the short term median.

Now we can calculate the effective median, for hard-forks 10 to 14 this is done by[^effective-median]:

\\(effectiveMedian = min(max(hf5PenaltyFreeZone, shortTermMedian), 50 * longTermMedian) \\)

From 15 onwards this is done by:

\\(effectiveMedian = min(max(longTermMedian, shortTermMedian), 50 * longTermMedian) \\)

## Median Weight For Coinbase Checks
Median Weight For Coinbase Checks

When checking coinbase transactions and block weight Monero uses yet another median weight :).

### Calculating Median Weight For Coinbase Checks
Calculating Median Weight For Coinbase Checks

Before hf 12 this is the median block weight over the last 100 blocks[^median-weight-coinbase-before-v12].

From hf 12 this is the [effective median weight](#effective-median-weight)[^median-weight-coinbase-from-v12]

---

[^minimum-max-weight]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_basic_impl.cpp#L69>

[^calculating-bw]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4289> and <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4408>

[^pre-hf-10-long-weight]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4577>

[^ltw-median]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4581>

[^hf-10-14-stc]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4593>

[^hf-15-adjustments]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4587>

[^long-term-weight]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4595>

[^minimum-effective-median]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4676>

[^pre-hf-10-effective-median]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4611>

[^hf-10+-effective-median-step-1]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4651>

[^effective-median]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4659-L4671>

[^median-weight-coinbase-before-v12]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1425-L1427>

[^median-weight-coinbase-from-v12]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1421>

# Block Reward
Block Reward

The block reward is the amount paid out to a miner for mining a block.

## Calculating Base Block Reward
Calculating Base Block Reward

The base block reward is the reward before factoring in the potential penalty for expanding blocks.

To calculate the base block reward you first need the total amount of coins already generated, then define:

[^money-supply] \\(moneySupply = 2^{64} -1 \\)

[^emission-speed-factor] \\(emissionSpeedFactor = 20 - (targetMinutes - 1) \\)

where `targetMinutes` is the [target block time](./difficulty.md#target-seconds) in minutes.

The `baseReward` is then calculated by:

[^base-reward] \\(baseReward = (moneySupply - alreadyGeneratedCoins) >> emissionSpeedFactor \\)

If `baseReward` falls below the final subsidy (0.3 XMR / minute) them set the `baseReward` to that instead [^final-base-reward].

## Calculating Block Reward
Calculating Block Reward

First calculate the [base block reward](#calculating-base-block-reward).

Now we need to get the [median weight for block rewards](weights.md#median-weight-for-coinbase-checks)

If the current block weight is not more than the median weight then the block reward is the base reward.

Otherwise, the block reward is:[^block-reward]

\\(blockReward = baseReward * (1 - (\frac{blockWeight}{effectiveMedianWeight} -1)^2) \\)

---

[^money-supply]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_config.h#L53>

[^emission-speed-factor]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_basic_impl.cpp#L87>

[^base-reward]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_basic_impl.cpp#L89>

[^final-base-reward]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_basic_impl.cpp#L90-L93>

[^block-reward]: <https://web.getmonero.org/library/Zero-to-Monero-2-0-0.pdf#subsection.7.3.3> && <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_basic_impl.cpp#L111-L127>

# Miner Transaction Rules
Miner Transaction Rules

## Introduction
Introduction

Miner transactions are handled differently to normal transactions, see [here](../transactions.md) for the rules on normal transactions.

## Rules
Rules

### Version
Version

The transactions version must be either 1 or 2[^versions-allowed].

The version can be 1 or 2 up to hard-fork 12 then it must be 2[^weird-version-rules].

### Input
Input

The transaction must only have one input, and it must be of type `txin_gen`[^input-type].

The height specified in the input must be the actual block height[^input-height].

### RingCT Type
RingCT Type

From hard-fork 12 version 2 miner transactions must have a ringCT type of `Null`[^null-ringct].

### Unlock Time
Unlock Time

The unlock time must be the current height + 60[^miner-unlock-time].

### Output Amounts
Output Amounts

The output, when summed, must not overflow[^outputs-overflow].

For _only_ hard-fork 3 the output amount must be a valid decomposed amount[^decomposed-amount], which means the amount must be
in [this](https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_basic/cryptonote_format_utils.cpp#L52) table.

### Total Outputs
Total Outputs

The [reward from the block](./reward.md#calculating-block-reward) + the total fees must not be more than the summed output amount[^total-output-amount].

For hard-fork 1 and from 13 onwards the summed output amount must equal the reward + fees[^exact-output-amount] this means from 2 till 12 miners can collect
less if they want less dust.

### Output Type
Output Type

The output type allowed depends on the hard-fork[^output-types]:

| hard-fork  | output type                          |
| ---------- | ------------------------------------ |
| 1 to 14    | txout_to_key                         |
| 15         | txout_to_key and txout_to_tagged_key |
| 16 onwards | txout_to_tagged_key                  |

> For hard-fork 15 both are allowed but the transactions outputs must all be the same type.

### Zero Amount V1 Output
Zero Amount V1 Output

Monero does not explicitly ban zero amount V1 outputs on miner transactions but the database throws an error if a 0 amount output doesn't have a commitment
[^zero-output] meaning they are banned.

### V2 Output Pool
V2 Output Pool

When adding version 2 miner transactions to the blockchain, put the outputs into the 0 amount pool and create dummy commitments of:[^v2-output]

\\(commitment = G + amount * H \\)

---

[^versions-allowed]: <https://github.com/monero-project/monero/blob/67d190ce7c33602b6a3b804f633ee1ddb7fbb4a1/src/cryptonote_basic/cryptonote_basic.h#L185>

[^weird-version-rules]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1371>

[^input-type]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1369-L1370>

[^input-height]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1379>

[^null-ringct]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1374>

[^miner-unlock-time]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1385>

[^outputs-overflow]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1388>

[^decomposed-amount]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1409>

[^total-output-amount]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1434>

[^exact-output-amount]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L1440-L1447>

[^output-types]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_format_utils.cpp#L960>

[^zero-output]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/blockchain_db/lmdb/db_lmdb.cpp#L1069>

[^v2-output]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/blockchain_db/blockchain_db.cpp#L234-L241>

# Transaction Rules
Transaction Rules

## Introduction
Introduction

This chapter does not include miner, coinbase, transactions as they are handled elsewhere, the rules for them are under [blocks](blocks.md)

## Index
Index

1. [Miscellaneous Rules](#miscellaneous-rules)
2. [Input Rules](./transactions/inputs.md)
3. [Output Rules](./transactions/outputs.md)
4. [Unlock Time](./transactions/unlock_time.md)
5. [Ring Signatures](./transactions/ring_signatures.md)
6. [RingCT](./transactions/ring_ct.md)

## Miscellaneous Rules
Miscellaneous Rules

### Version
Version

Version 0 is never allowed[^tx-v0].

The max transaction version is 1 up to hard fork 4 then the max is 2[^max-tx-version].

The minimum tx version is 1 up until version 6 then if the [number of un-mixable inputs](#minimum-decoys)
is 0 the minimum is 2 otherwise 1[^min-tx-version] so a version 1 transaction is allowed if the amount
it's spending does not have enough outputs with the same amount to mix with.

### Transaction Size
Transaction Size

The size of the `transaction blob` must not be bigger than 1 million bytes[^tx-size-limit].

From v8, the transaction's _weight_ must not be bigger than half of the [block penalty free zone](./blocks/weights.md#penalty-free-zone) minus 600[^tx-weight_limit].

#### Calculating Transaction Weight
Calculating Transaction Weight

For all transactions that don't use bulletproofs or bulletproofs+ the weight is just the length of the transaction blob.[^weight-pre-bp]

For bulletproofs(+) transactions we add a "clawback" onto the transaction.

To calculate the "clawback" we fist define a `bpBase` which is the size of a 2 output proof, normalized to 1 proof by dividing by 2[^bp-base]:

for bulletproofs: \\(fields = 9\\)

for bulletproofs+: \\(fields = 6\\)

\\(bpBase = \frac{(32 * (fields + 7 * 2))}{2}\\)

Next we calculate the size of the bulletproofs(+) field by first getting the first power of 2 above or equal to the number of outputs: `firstPower2AboveNumbOuts`.

If `firstPower2AboveNumbOuts` is <= 2 then the \\(clawback = 0\\)[^fp2-less-than-2].

Next define the number of L and R elements[^lr-elements]: \\(nlr = firstPower2AboveNumbOuts + 6\\)

now the size of the bulletproofs(+) field is[^bp+-size]:

\\(bpSize = 32 * (fields + 2 * nlr)\\)

now the `clawback` is[^clawback]:

\\( clawback = \frac{(bpBase * firstPower2AboveNumbOuts - bpSize) * 4}{ 5} \\)

To get the transaction weight now you just get the length of the transaction blob and add this `clawback`[^bp-tx-weight].

---

[^tx-v0]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/tx_pool.cpp#L152>

[^max-tx-version]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3418>

[^min-tx-version]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3425>

[^tx-size-limit]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/cryptonote_core.cpp#L791>
and <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_basic_impl.cpp#L78>

[^tx-weight_limit]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/tx_pool.cpp#L117> && <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/tx_pool.cpp#L221>

[^weight-pre-bp]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_basic/cryptonote_format_utils.cpp#L447-L453>

[^bp-base]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_basic/cryptonote_format_utils.cpp#L110C40-L110C40>

[^fp2-less-than-2]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_basic/cryptonote_format_utils.cpp#L112>

[^lr-elements]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_basic/cryptonote_format_utils.cpp#L117>

[^bp+-size]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_basic/cryptonote_format_utils.cpp#L118>

[^clawback]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_basic/cryptonote_format_utils.cpp#L122>

[^bp-tx-weight]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_basic/cryptonote_format_utils.cpp#L457>

# Transaction Inputs
Transaction Inputs

## Introduction
Introduction

These rules apply to transaction inputs, excluding miner transactions.

## Index
Index

1. [Necessary Functions/Definitions](#functionsdefinitions)
2. [Rules](#rules)

## Necessary Functions/Definitions
Necessary Functions/Definitions

### Default Minimum Decoys
Default Minimum Decoys

This is the default number of decoys an input must at least have.

> There are exceptions to this being the minimum decoy size for all transactions. See further down in [Rules](#rules).

| Hard-Fork | Minimum Decoys[^min-decoys] |
| --------- | --------------------------- |
| 1         | N/A                         |
| 2 to 5    | 2                           |
| 6         | 4                           |
| 7         | 6                           |
| 8 to 14   | 10                          |
| 15+       | 15                          |

### Minimum And Maximum Decoys Used
Minimum And Maximum Decoys Used

To check a transaction input's `ring` size we must first get the minimum and maximum number of `decoys`
used in the transactions inputs[^min-max-decoys].

So if this was our transactions:

| Input     | 1  | 2 | 3  |
| --------- | -- | - | -- |
| Ring size | 12 | 8 | 16 |

The minimum and maximum amount of decoys would be 7 and 15 respectively.

### Mixable And Un-Mixable Inputs
Mixable And Un-Mixable Inputs

A mixable input is one that has enough outputs on the chain with the same amount to be able to build a ring with the
minimum amount of decoys needed.

A ringCT input, aka an output with 0 amount, is always considered mixable[^0-amt-mixable].

For other inputs you first get the amount of outputs on chain with that amount and check if that's less than or equal
to the [default minimum amount of decoys](#default-minimum-decoys) if it is then the input is un-mixable otherwise it is
mixable[^check-mixability].

## Rules
Rules

### No Empty Inputs
No Empty Inputs

The transaction must have at least 1 input[^no-empty-ins].

### No Empty decoys
No Empty decoys

All inputs must have decoys[^empty-decoys].

### Input Type
Input Type

All inputs must be of type `txin_to_key`[^input-types].

### Inputs Must Not Overflow
Inputs Must Not Overflow

The inputs when summed must not overflow a `u64` and the outputs when summed must not either[^amount-overflow].

### Unique Ring Members
Unique Ring Members

From hard-fork 6, all ring members in an input must be unique, this is done by checking that
no `key_offset` after the first is 0[^unique-ring].

### Unique Key Image
Unique Key Image

The key image must be unique in a transaction[^key-images-in-tx] and the whole chain [^key-images-in-chain].

### Torsion Free Key Image
Torsion Free Key Image

The key image must be a canonical prime order point[^torsion-free-keyimage].

### Minimum Decoys
Minimum Decoys

These rules are in effect from hard fork 2.

First you get the [minimum number of decoys used in the transaction](#minimum-and-maximum-decoys-used).

Then you get the [amount of mixable and un-mixable inputs](#mixable-and-unmixable-inputs).

Now get the [default minimum decoys allowed for the current hard-fork](#default-minimum-decoys).

If the minimum amount of decoys used in the transaction is less than the default minimum decoys allowed then the transaction is only
allowed if there is at least one input which is un-mixable[^tx-without-minimum-decoys].

If there is an un-mixable then the transaction is not allowed to have more than 1 mixable input as well.

Special rules[^min-decoys-special-rules]:

- For hard-fork 15, both 10 and 15 decoys are allowed.
- From hard-fork 8 upwards, the minimum amount of decoys used in a transaction must be equal to the minimum allowed.

### Equal Number Of Decoys
Equal Number Of Decoys

From hard-fork 12, all inputs must have the same number of decoys[^equal-decoys].

### Sorted Inputs
Sorted Inputs

From hard-fork 7, the inputs must be sorted by key image, in descending lexicographic order[^sorted-kis].

### 10 Block Lock
10 Block Lock

From hard-fork 12, all ring members must be at least 10 blocks old[^minimum-out-age].

### The Output Must Exist
The Output Must Exist

The output a transaction references must exist in the chain[^output-must-exist].

### The Output Must Not Be Locked
The Output Must Not Be Locked

The outputs, which are referenced in the inputs, unlock time must have passed, see the [chapter on unlock time](./unlock_time.md).

---

[^min-decoys]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3345>

[^min-max-decoys]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3369-L3373>

[^0-amt-mixable]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3357>

[^check-mixability]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3361-L3367>

[^no-empty-ins]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/cryptonote_core.cpp#L1125>

[^empty-decoys]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3473>

[^input-types]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_format_utils.cpp#L844>

[^amount-overflow]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_format_utils.cpp#L871>

[^unique-ring]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/cryptonote_core.cpp#L1309>

[^key-images-in-tx]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/cryptonote_core.cpp#L1297>

[^key-images-in-chain]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3475>

[^torsion-free-keyimage]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/cryptonote_core.cpp#L1324>

[^tx-without-minimum-decoys]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3392>

[^min-decoys-special-rules]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3406-L3410>

[^equal-decoys]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3378>

[^sorted-kis]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3435>

[^minimum-out-age]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3533>

[^output-must-exist]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3995>

# Transaction Outputs
Transaction Outputs

## Introduction
Introduction

These rules apply to transaction outputs, excluding miner transaction outputs.

## Rules
Rules

### Outputs Must Not Overflow
Outputs Must Not Overflow

The outputs when summed must not overflow a u64[^amount-overflow].

### Output Amount
Output Amount

For version 1, txs sum of the outputs must be less than the sum of the inputs, the difference between the
inputs and the outputs is then the fee.[^more-in-than-out] The amount of each output must also not be zero.[^zero-output]

From hard-fork 2, version 1 transaction output amounts also must be validly decomposed[^decomposed-amounts].
A valid decomposed amount is an amount contained in [this table](https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_format_utils.cpp#L52)

For version 2, txs all outputs must have a zero amount.[^v2-output-amount]

### Output Keys Canonical
Output Keys Canonical

All output public keys must be `canonical points`[^output-key-canonical].

> This was added as a rule in hard-fork 4 but that check is redundant as it was done before that.
> So how did invalid keys get on the chain? [miner txs](./blocks/miner_tx.md).

### Output Type
Output Type

The output type allowed depends on the hard-fork[^output-types]:

| hard-fork  | output type                          |
| ---------- | ------------------------------------ |
| 1 to 14    | txout_to_key                         |
| 15         | txout_to_key and txout_to_tagged_key |
| 16 onwards | txout_to_tagged_key                  |

> For hard-fork 15, both are allowed but the transactions outputs must all be the same type[^same-output-type].

### 2 Outputs
2 Outputs

From hard-fork 12, version 2 transactions (RCT) must have 2 outputs[^minimum-2-outs].

---

[^amount-overflow]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_format_utils.cpp#L871>

[^more-in-than-out]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/cryptonote_core.cpp#L1163> and <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/tx_pool.cpp#L190-L204>

[^zero-output]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_format_utils.cpp#L862>

[^decomposed-amounts]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3048>

[^v2-output-amount]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_core/blockchain.cpp#L3059>

[^output-key-canonical]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_format_utils.cpp#L865>

[^output-types]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_format_utils.cpp#L960>

[^same-output-type]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_format_utils.cpp#L984>

[^minimum-2-outs]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_core/blockchain.cpp#L3324>

# Unlock Time
Unlock Time

To spend an output the output's unlock time must have passed.

## Interpreting An Unlock Time
Interpreting An Unlock Time

The unlock time is just a 64-bit unsigned number. It is interpreted as a block height if less than 500,000,000 otherwise it's a Unix timestamp[^interpreting-unlock-time].

## Checking The Output Is Unlocked
Checking The Output Is Unlocked

### Block Height
Block Height

First you get the top blocks height and add one, we do this because we are checking if
the transaction is allowed in the next block not the last.

We now check if this height is greater than or equal to the unlock time if it is then
accept the block[^height-accepting].

### Timestamp
Timestamp

#### Getting The Current Time
Getting The Current Time

Before hard-fork 13, this was done by just getting the computer's time, from hf 13 onwards, we use
an average over the last blocks[^getting-time].

Monero uses the last 60 blocks to get an average, if the `chain height` is less than
60, just use the current time[^height-less-60].

First you get the median timestamp of the last 60 blocks. We then project this
timestamp to match approximately when the block being validated will appear, to do
this we do[^median-timestamp]:

\\(adjustedMedian = median + \frac{(TimestampWindow + 1) * DifficultyTarget}{2} \\)

where:

\\(TimestampWindow = 60\\)

\\(DifficultyTarget = 120\\)

You then get the top block's timestamp and add the target seconds per block[^adjusting-top-block].

The timestamp we use is then the minimum out of the adjusted median and adjusted most
recent timestamp[^minimum-timestamp].

### Checking Timestamp Has Passed
Checking Timestamp Has Passed

Now with our timestamp we add the [target seconds](../blocks/difficulty.md#target-seconds)
per block and check if this is more than or equal to the unlock
time[^checking-timestamp].

---

[^interpreting-unlock-time]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3921>

[^height-accepting]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3925>

[^getting-time]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3933>

[^height-less-60]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4011>

[^median-timestamp]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4024-L4028>

[^adjusting-top-block]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4032>

[^minimum-timestamp]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L4036>

[^checking-timestamp]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3934>

# Transaction Version 1 Rules
Transaction Version 1 Rules

## Introduction
Introduction

These rules apply only to version 1, pre-ringCT, transactions.

## Rules
Rules

### Amount Of Ring Signatures
Amount Of Ring Signatures

The amount of ring signatures must be the same as the number of inputs[^amt-of-ring-sigs].

### Amount Of Signatures In A Ring
Amount Of Signatures In A Ring

For a ring signature at a certain index, the input at that same index must have the same amount of ring members as the ring signature has signatures[^amt-of-sigs].

### Signatures Must Be Canonical
Signatures Must Be Canonical

Every signature's c and r value must be `canonical scalars`[^canonical-sig].

### Ring Members Must Be Valid Points
Ring Members Must Be Valid Points

All outputs used as ring members must be valid canonical points[^valid-members].

### The Ring Signature Must Be Valid
The Ring Signature Must Be Valid

The ring signature must be correctly formed[^ring-sig-correct].

---

[^amt-of-ring-sigs]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3485> and <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_basic.h#L266>

[^amt-of-sigs]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_core/blockchain.cpp#L3999> and <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/cryptonote_basic/cryptonote_basic.h#L271-L282>

[^canonical-sig]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/crypto/crypto.cpp#L735>

[^valid-members]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/crypto/crypto.cpp#L738>

[^ring-sig-correct]: <https://github.com/monero-project/monero/blob/eac1b86bb2818ac552457380c9dd421fb8935e5b/src/crypto/crypto.cpp#L711>

# Ring Confidential Transactions
Ring Confidential Transactions

## Introduction
Introduction

Ring confidential transactions are version 2 Monero transactions which keep amounts hidden. They were activated at hard-fork 4. There are multiple
types of RingCT transactions that were activated and deprecated at different hard-forks.

## Definitions
Definitions

OutPK:
A Pedersen commitment to the output amount.

Pseudo-outs:
A Pedersen commitment to the true spends amount with a different mask, such that the sum of the pseudo-outs is the same as the sum of the outPKs + fee * H.

## Index
Index

1. [Rules That Apply To All Types](#rules-that-apply-to-all-types)
2. [Simple Types Rules](#simple-types-rules)
3. [Borromean Rules](./ring_ct/borromean.md)
4. [MLSAG Rules](./ring_ct/mlsag.md)
5. [Bulletproofs Rules](./ring_ct/bulletproofs.md)
6. [CLSAG Rules](./ring_ct/clsag.md)
7. [Bulletproofs+ Rules](./ring_ct/bulletproofs+.md)

## Rules That Apply To All Types
Rules That Apply To All Types

### Type
Type

RingCT type define the proofs used in the transaction, the ringCT types allowed depend on the hard-fork:

| Type (Name)      | Short description                                                     | Hard Fork allowed                                          | Hard Fork disallowed                                                  |
| ---------------- | --------------------------------------------------------------------- | ---------------------------------------------------------- | --------------------------------------------------------------------- |
| 0 (NULL)         | No ringCT signatures, used for coinbase transactions                  | 4 (only miner transactions) [^first-three-type-activation] | Still allowed                                                         |
| 1 (Full)         | A single aggregate MLSAG signature with borromean range proofs        | 4 [^first-three-type-activation]                           | 9 [^bulletproof-activated-borromean-disallowed]                       |
| 2 (Simple)       | MLSAG signatures per input with borromean range proofs                | 4 [^first-three-type-activation]                           | 9 [^bulletproof-activated-borromean-disallowed]                       |
| 3 (Bulletproof)  | MLSAG signatures per input with a single bulletproof for all outputs  | 8 [^bulletproof-activated-borromean-disallowed]            | 11 [^bulletproof2-activated-bulletproof-disallowed]                   |
| 4 (Bulletproof2) | Uses the same signatures as type 3                                    | 10 [^bulletproof2-activated-bulletproof-disallowed]        | 14 (except 2 transactions) [^clsag-activated-bulletproof2-disallowed] |
| 5 (CLSAG)        | CLSAG signatures per input with a single bulletproof for all outputs  | 13 [^clsag-activated-bulletproof2-disallowed]              | 16 [^bulletproof+-activated-clsag-disallowed]                         |
| 6 (Bulletproof+) | CLSAG signatures per input with a single bulletproof+ for all outputs | 15 [^bulletproof+-activated-clsag-disallowed]              | Still allowed                                                         |
| 6+               | Future type not currently allowed                                     | Not allowed [^future-rct-types]                            | Not allowed                                                           |

There are 2 type 4 RCT transactions that are allowed after hard-fork 13, this was due to a bug in which transactions added to the txpool before a fork
were not being checked for new fork rules they are:
`c5151944f0583097ba0c88cd0f43e7fabb3881278aa2f73b3b0a007c5d34e910` and `6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c`[^grandfathered-txs].

### OutPKs Valid Points
OutPKs Valid Points

All outPKs must be canonically encoded points[^outPKs-valid-points].

## Simple Types Rules
Simple Types Rules

These rules apply to all RCT "simple" types, which are all except type "FULL".

### Pseudo-outs Valid Points
Pseudo-outs Valid Points

This rule applies to the pseudo-outs, from type 3 (Bulletproof) the pseudo-outs field moved to the prunable RCT section from the non-prunable section.

The pseudo-outs must all be canonically encoded points[^pseudo-outs-valid-points].

### Pseudo-outs OutPKs Balance
Pseudo-outs OutPKs Balance

The sum of the pseudo-outs must equal the sum of the OutPKs + fee * H:[^simple-amounts-balance]

\\(\sum PseudoOuts == \sum outPK + fee * H \\)

---

[^first-three-type-activation]: There is no direct code allowing these types of RingCT, these are the original types that got activated when version 2 transactions
got activated

[^bulletproof-activated-borromean-disallowed]: <https://github.com/monero-project/monero/blob/master/src/cryptonote_core/blockchain.cpp#L3083-L3107>

[^bulletproof2-activated-bulletproof-disallowed]: <https://github.com/monero-project/monero/blob/master/src/cryptonote_core/blockchain.cpp#L3108-L3130>

[^clsag-activated-bulletproof2-disallowed]: <https://github.com/monero-project/monero/blob/master/src/cryptonote_core/blockchain.cpp#L3132-L3166>

[^bulletproof+-activated-clsag-disallowed]: <https://github.com/monero-project/monero/blob/master/src/cryptonote_core/blockchain.cpp#L3168-L3193>

[^future-rct-types]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctTypes.h#L335>

[^grandfathered-txs]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_core/blockchain.cpp#L3150>

[^outPKs-valid-points]: For simple types: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L1444>,
For type FULL: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L829-L829>

[^pseudo-outs-valid-points]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L1449>

[^simple-amounts-balance]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L1453>

# Borromean Rules
Borromean Rules

## Introduction
Introduction

These rules apply to all ringCT types that use Borromean ring signatures to prove an output amount is in the correct range.

## Rules
Rules

### Number Of Borromean Range Proofs
Number Of Borromean Range Proofs

The amount of Borromean range proofs must be the same as the number of outputs.[^numb-borro]

### Ci Valid Points
Ci Valid Points

Each Ci (bit commitment) must be canonically encoded points.[^ci-valid-points]

### Sum Ci
Sum Ci

For a range proof at a certain index the sum of each Ci must equal the outPK at that index.[^sum-ci]

### Borromean Scalar Encoding
Borromean Scalar Encoding

Monero does not check that the scalars `s0` and `s1` are reduced this leads to them, if not reduced, being interpreted as a different scalar by the `slide` function
which calculates the 5-NAF of the number. The `slide` function restricts its output to 256 bytes however if the last bit is set on the input this could lead to the
5-NAF of the scalar being 257 bytes long. There are scalars on the chain which have this behavior.[^scalar-report]

The scalar `ee` must be a fully reduced scalar as it is compared against the raw bytes of an output from the `hash_to_scalar` function.[^s0-s1-ee-encoding]

### The Borromean Ring Must Be Valid
The Borromean Ring Must Be Valid

To verify a Borromean ring signature is valid you must first set up the public keys that the ring will be verified with, one member of the ring will be a Ci the
other will be (\\(Ci - H * 2^X \\)), where X is the index of the Ci. By setting up the ring like this the prover will only know the discreet log of a
ring member if either the Ci is a commitment to 0 or \\(2^X\\)[^public-key-setup].

After setting up the public keys the actual borromean rings must be valid.[^ring-valid]

---

[^numb-borro]: <https://github.com/monero-project/monero/blame/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctTypes.h#L480>

[^ci-valid-points]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L581>

[^sum-ci]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L590>

[^scalar-report]: <https://www.moneroinflation.com/static/data_py/report_scalars_df.pdf>

[^s0-s1-ee-encoding]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L213-L222>

[^public-key-setup]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L574-L577>

[^ring-valid]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L208>

# MLSAG Rules
MLSAG Rules

## Introduction
Introduction

These rules are split into 3 sections: Full, Simple and Both. Full is for RCT type Full and Simple are for the other RCT types
that use MLSAG signatures.

> Simple is not just for RCT type Simple!

## Index
Index

1. [Full Rules](#full-rules)
2. [Simple Rules](#simple-rules)

## Full Rules
Full Rules

### Creating The Ring Matrix (Full)
Creating The Ring Matrix (Full)

For RCT type full the ring matrix contains every inputs ring members: [^full-matrix]

(The signer owns a whole column)

```bob
         .-------.-------.-------.- - - -.     
         | I1 R1 | I1 R2 | I1 R3 | ..... |  
         | I2 R1 | I2 R2 | I2 R3 | ..... |    
         | I3 R1 | I3 R2 | I3 R3 | ..... |
           .....   .....   .....   .....  
         |   A   |   A   |   A   | ..... | <-.
         '-------'-------'-------'-------'   |              
                                             |  
I = Input                                    |
R = Ring member                              |
A = Pedersen Commitment                      |
```

The last row contains: \\(\sum CommitmentsAtIndex - \sum outPK - fee * H \\) [^full-last-row]

Where CommitmentsAtIndex are the ring members commitments in that column.

Which means that for the true spends column the entry in the last row will be commitment to 0.

By structuring the matrix like this the true spend has to be the same index in each inputs ring,
which is not good for privacy.

### Number Of Ring Members
Number Of Ring Members

There must be the same amount of ring members in each inputs ring.[^full-numb-ring-members]

### One MLSAGs
One MLSAGs

There must be only one MLSAG signature.[^numb-mlsags]

## Simple Rules
Simple Rules

### Creating The Ring Matrix (Simple)
Creating The Ring Matrix (Simple)

For simple RCT types the ring matrix only contains the ring members of a single input: [^simple-matrix]

```bob
         .-------.-------.-------.- - - -.     
         | IX R1 | IX R2 | IX R3 | ..... |     
         |   A   |   A   |   A   | ..... | <-.
         '-------'-------'-------'- - - -'   |             
                                             |  
I = Input                                    |
R = Ring member                              |
A = Pedersen Commitment                      |
```

The last row contains the ring members commitment minus the pseudo-out for this input.[^simple-last-row]

### Simple Number Of MLSAGs
Simple Number Of MLSAGs

There must be the same amount of MLSAG signatures as there are inputs.[^numb-mlsags]

## Rules That Apply To Both
Rules That Apply To Both

### More Than One Ring Member
More Than One Ring Member

There must be more than one ring member.[^more-than-one-ring-member]

### SS Size
SS Size

The ss field must be the same length as the key matrix[^ss-size] and each ss member lengths must be the same as the matrix's rows. [^ss-member-size]

### SS, CC Canonical Encoding
SS, CC Canonical Encoding

Every ss element and cc must be fully reduced scalars.[^ss-cc-reduced]

### Key Images Not Identity
Key Images Not Identity

All the key images must not be equal to the identity point.[^ki-not-identity]

### The MLSAG Signature Must Be Correct
The MLSAG Signature Must Be Correct

The signature must be valid.[^mlsag-valid]

---

[^full-matrix]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L802>

[^full-last-row]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L827-L833>

[^full-numb-ring-members]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L810>

[^numb-mlsags]: <https://github.com/monero-project/monero/blame/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctTypes.h#L537-L540C28>s

[^simple-matrix]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L841>

[^simple-last-row]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L861-L864>

[^more-than-one-ring-member]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L462>

[^ss-size]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L469>

[^ss-member-size]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L471>

[^ss-cc-reduced]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L477-L480>

[^ki-not-identity]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L487>

[^mlsag-valid]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L460>

# Bulletproofs Rules
Bulletproofs Rules

## Introduction
Introduction

These rules apply to all ringCT types that use bulletproofs.

## Rules
Rules

### L & R Length
L & R Length

The Length of the L & R fields must be the same, they must both be equal to \\( 6 + log_2(firstPower2AboveNumbOuts) \\).[^L-R-Size]

Where `firstPower2AboveNumbOuts` is the first power of 2 above or equal to the amount of outputs in the transaction, so:

If outputs = 3, firstPower2AboveNumbOuts = 4.

If outputs = 8, firstPower2AboveNumbOuts = 8.

### Number Of Bulletproofs
Number Of Bulletproofs

There must only be one bulletproof in a transaction.[^one-bulletproof]

### Max Outputs
Max Outputs

The amount of outputs in the transaction must not be more 16 [^max-outputs]

### At Least One Output
At Least One Output

There must be at least one element of V, which is constructed from the outPKs which must have the same number of elements as the outputs.[^one-out]

### Canonical Encoding
Canonical Encoding

`taux`, `mu`, `a`, `b`, `t` must all be fully reduced scalars[^canonical-scalars].

All the elements of `V`, `L`, `R` and `A`, `T1`, `T2` and `S` must all be valid, canonically encoded points.[^canonical-points]

### The Bulletproof Must Be Valid
The Bulletproof Must Be Valid

The bulletproof must pass verification. [^bulletproof-valid]

---

[^L-R-Size]: <https://github.com/monero-project/monero/blob/master/src/ringct/rctTypes.cpp#L300-L304> && <https://github.com/monero-project/monero/blob/master/src/ringct/bulletproofs.cc#L862-L863>

[^one-bulletproof]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_basic/cryptonote_format_utils.cpp#L197>

[^max-outputs]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_core/cryptonote_core.cpp#L877>

[^one-out]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/bulletproofs.cc#L839>

[^canonical-scalars]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/bulletproofs.cc#L833-L837>

[^canonical-points]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/bulletproofs.cc#L919-L930>

[^bulletproof-valid]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/bulletproofs.cc#L810>

# CLSAG Rules
CLSAG Rules

## Introduction
Introduction

These rules apply to all ringCT types that use CLSAG signatures.

## Rules
Rules

### Number Of CLSAGs
Number Of CLSAGs

There must be the same number of CLSAG signatures as there are inputs.[^numb-clsags]

### `s` Size
`s` Size

The `s` field must have has many elements as the amount of ring members.[^s-size]

### Canonical Encoding
Canonical Encoding

All `s` scalars must be fully reduced, the `c1` scalar must be fully reduced[^scalars-reduced] and the `D` point must be canonically encoded.[^D-canonical]

### Key Images Not Identity
Key Images Not Identity

The key image and 8 * `D`, the commitment key image, must both not be the identity point.[^kis-not-identity]

### The CLSAG Signature Must Be Correctly Formed
The CLSAG Signature Must Be Correctly Formed

The signature must be valid.[^clsag-valid]

---

[^numb-clsags]: <https://github.com/monero-project/monero/blame/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctTypes.h#L496>

[^s-size]: <https://github.com/monero-project/monero/blame/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L880>

[^scalars-reduced]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L881-L883>

[^D-canonical]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L894>

[^kis-not-identity]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L895> and <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L884>

[^clsag-valid]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctSigs.cpp#L872>

# Bulletproofs+ Rules
Bulletproofs+ Rules

## Introduction
Introduction

These rules apply to all ringCT types that use bulletproofs+.

## Rules
Rules

### L & R Length
L & R Length

The Length of the L & R fields must be the same, they must both be equal to \\( 6 + log_2(firstPower2AboveNumbOuts) \\).[^L-R-Size]

Where `firstPower2AboveNumbOuts` is the first power of 2 above or equal to the amount of outputs in the transaction, so:

If outputs = 3, firstPower2AboveNumbOuts = 4.

If outputs = 8, firstPower2AboveNumbOuts = 8.

### Number Of Bulletproofs
Number Of Bulletproofs

There must only be one bulletproof in a transaction.[^one-bulletproof+]

### Max Outputs
Max Outputs

The amount of outputs in the transaction must not be more than 16 [^max-outputs]

### Canonical Encoding
Canonical Encoding

`r1`, `s2`, `d1` must all be canonically encoded, reduced, scalars.[^scalars-reduced] All the points of `V`, `L` and `R` must be canonically encoded and `A1`, `B` and
`A` must canonically encoded points.[^canonical-points]

### At Least One Output
At Least One Output

There must be at least one element of V, which is constructed from the outPKs which must have the same number of elements as the outputs.[^one-out]

### The Bulletproof Must Be Valid
The Bulletproof Must Be Valid

The bulletproof must pass verification. [^bulletproof+-valid]

[^L-R-Size]: <https://github.com/monero-project/monero/blob/master/src/ringct/rctTypes.cpp#L300-L304> && <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/bulletproofs_plus.cc#L850>

[^one-bulletproof+]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_basic/cryptonote_format_utils.cpp#L173>

[^max-outputs]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/cryptonote_core/cryptonote_core.cpp#L887>

[^scalars-reduced]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/bulletproofs_plus.cc#L825-L827>

[^canonical-points]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/bulletproofs_plus.cc#L931-L939> && <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/rctOps.cpp#L415>

[^one-out]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/bulletproofs_plus.cc#L829>

[^bulletproof+-valid]: <https://github.com/monero-project/monero/blob/ac02af92867590ca80b2779a7bbeafa99ff94dcb/src/ringct/bulletproofs_plus.cc#L799>

# P2P Network
P2P Network

This chapter contains descriptions of Monero's peer to peer network, including messages, flows, etc.

# Levin Protocol
Levin Protocol

This chapter describes the levin protocol.

## Buckets
Buckets

A Bucket is a single piece of data that the levin protocol parser can decode, it will contain a p2p message, or it will be part of a chain
of buckets that will be combined into a single message.

### Bucket Format
Bucket Format

| Field  | Type                          | Size (bytes) |
|--------|-------------------------------|--------------|
| Header | [BucketHeader](#bucketheader) | 33           |
| Body   | bytes                         | dynamic      |

### BucketHeader
BucketHeader

Format[^header-format]:

| Field            | Type   | Size (bytes) |
|------------------|--------|--------------|
| Signature        | LE u64 | 8            |
| Size             | LE u64 | 8            |
| Expect Response  | bool   | 1            |
| Command          | LE u32 | 4            |
| Return Code      | LE i32 | 4            |
| Flags            | LE u32 | 4            |
| Protocol Version | LE u32 | 4            |

#### Signature
Signature

The signature field is fixed for every bucket and is used to tell apart peers running different protocols.

Its value should be `0x0101010101012101` [^signature]

#### Size
Size

This field represents the size of the buckets body.

#### Expect Response
Expect Response

Messages with the expect response field set must be responded to in order, other messages are still allowed in between responses.

#### Command
Command

This field is an identifier for what specific message the bucket's body contains.

#### Return Code
Return Code

This field represents the status of the response from the peer, requests and notifications should set this to `0` and successful
responses should be `1`.

#### Flags
Flags

This is a bit-flag field that determines what type of bucket this is[^flags]:

| Type           | Bits set    |
| -------------- | ----------- |
| Request        | `0000_0001` |
| Response       | `0000_0010` |
| Start Fragment | `0000_0100` |
| End Fragment   | `0000_1000` |
| Dummy          | `0000_1100` |

#### Protocol Version
Protocol Version

This is a fixed value of 1.

## Bucket Body
Bucket Body

All bucket bodies are serialized in the epee binary format which is described here: https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/docs/PORTABLE_STORAGE.md

Exact message types are described in the next chapters.

---

[^header-format]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/contrib/epee/include/net/levin_base.h#L62>

[^signature]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/contrib/epee/include/net/levin_base.h#L38>

[^flags]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/contrib/epee/include/net/levin_base.h#L79-L82>

# Admin Messages
Admin Messages

This chapter describes admin messages, and documents the current admin messages. Admin messages are a subset of messages that handle connection
creation, making sure connections are still alive, and sharing peer lists.

## Levin
Levin

All admin messages are in the request/response levin format. This means requests will set the [expect response bit](./levin.md#expect-response) and
responses will set the return code to [`1`](./levin.md#return-code).

## Messages
Messages

### Handshake
Handshake

ID: `1001`[^handshake-id]

#### Request [^handshake-req] { #handshake-request }
Request [^handshake-req] { #handshake-request }

| Fields         | Type                                                  | Description                          |
|----------------|-------------------------------------------------------|--------------------------------------|
| `node_data`    | [basic node data](../common_types.md#basic-node-data) | Static information about our node    |
| `payload_data` | [core sync data](../common_types.md#core-sync-data)   | Information on the node's sync state |

#### Response [^handshake-res] { #handshake-response }
Response [^handshake-res] { #handshake-response }

| Fields               | Type                                                                     | Description                             |
|----------------------|--------------------------------------------------------------------------|-----------------------------------------|
| `node_data`          | [basic node data](../common_types.md#basic-node-data)                    | Static information about our node       |
| `payload_data`       | [core sync data](../common_types.md#core-sync-data)                      | Information on the node's sync state    |
| `local_peerlist_new` | A Vec of [peer list entry base](../common_types.md#peer-list-entry-base) | A list of peers in the node's peer list |

### Timed Sync
Timed Sync

ID: `1002`[^timed-sync-id]

#### Request [^timed-sync-req] { #timed-sync-request }
Request [^timed-sync-req] { #timed-sync-request }

| Fields         | Type                                                | Description                          |
| -------------- | --------------------------------------------------- | ------------------------------------ |
| `payload_data` | [core sync data](../common_types.md#core-sync-data) | Information on the node's sync state |

#### Response [^timed-sync-res] { #timed-sync-response }
Response [^timed-sync-res] { #timed-sync-response }

| Fields               | Type                                                                     | Description                             |
|----------------------|--------------------------------------------------------------------------|-----------------------------------------|
| `payload_data`       | [core sync data](../common_types.md#core-sync-data)                      | Information on the node's sync state    |
| `local_peerlist_new` | A Vec of [peer list entry base](../common_types.md#peer-list-entry-base) | A list of peers in the node's peer list |

### Ping
Ping

ID: `1003`[^ping-id]

#### Request [^ping-req] { #ping-request }
Request [^ping-req] { #ping-request }

No data is serialized for a ping request.

#### Response [^ping-res] { #ping-response }
Response [^ping-res] { #ping-response }

| Fields    | Type   | Description                       |
| --------- | ------ | --------------------------------- |
| `status`  | string | Will be `OK` for successful pings |
| `peer_id` | u64    | The self assigned id of the peer  |

### Request Support Flags
Request Support Flags

ID: `1007`[^support-flags]

#### Request [^sf-req] { #support-flags-request }
Request [^sf-req] { #support-flags-request }

No data is serialized for a support flags request.

#### Response [^sf-res] { #support-flags-response }
Response [^sf-res] { #support-flags-response }

| Fields          | Type | Description                                                  |
| --------------- | ---- | ------------------------------------------------------------ |
| `support_flags` | u32  | The peer's [support flags](../common_types.md#support-flags) |

---

[^handshake-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L213>

[^handshake-req]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L215>

[^handshake-res]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L227>

[^timed-sync-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L249>

[^timed-sync-req]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L251>

[^timed-sync-res]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L260>

[^ping-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L284>

[^ping-req]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L288>

[^ping-res]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L297>

[^support-flags]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L316>

[^sf-req]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L318>

[^sf-res]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L325>

# Protocol Messages
Protocol Messages

This chapter describes protocol messages, and documents the current protocol messages. Protocol messages are used to share protocol data
like blocks and transactions.

## Levin
Levin

All protocol messages are in the notification levin format. Although there are some messages that fall under requests/responses, levin will treat them as notifications.

All admin messages are in the request/response levin format. This means requests will set the [expect response bit](../levin.md#expect-response) and
responses will set the return code to [`1`](../levin.md#return-code).

## Messages
Messages

### Notify New Block
Notify New Block

ID: `2001`[^notify-new-block-id]

| Fields                      | Type                                                            | Description              |
| --------------------------- | --------------------------------------------------------------- | ------------------------ |
| `b`                         | [Block Complete Entry](../common_types.md#block-complete-entry) | The full block           |
| `current_blockchain_height` | u64                                                             | The current chain height |

### Notify New Transactions
Notify New Transactions

ID: `2002`[^notify-new-transactions-id]

| Fields              | Type              | Description                                            |
| ------------------- | ----------------- | ------------------------------------------------------ |
| `txs`               | A vector of bytes | The txs                                                |
| `_`                 | Bytes             | Padding to prevent traffic volume analysis             |
| `dandelionpp_fluff` | bool              | True if this message contains fluff txs, false if stem |

### Notify Request Get Objects
Notify Request Get Objects

ID: `2003`[^notify-request-get-objects-id]

| Fields   | Type                                               | Description                                                |
|----------|----------------------------------------------------|------------------------------------------------------------|
| `blocks` | A vector of [u8; 32] serialized as a single string | The block IDs requested                                    |
| `prune`  | bool                                               | True if we want the blocks in pruned form, false otherwise |

### Notify Response Get Objects
Notify Response Get Objects

ID: `2004`[^notify-response-get-objects-id]

| Fields                      | Type                                                                        | Description                    |
| --------------------------- | --------------------------------------------------------------------------- | ------------------------------ |
| `blocks`                    | A vector of [Block Complete Entry](../common_types.md#block-complete-entry) | The blocks that were requested |
| `missed_ids`                | A vector of [u8; 32] serialized as a single string                          | IDs of any missed blocks       |
| `current_blockchain_height` | u64                                                                         | The current blockchain height  |

### Notify Request Chain
Notify Request Chain

ID: `2006`[^notify-request-chain-id]

| Fields      | Type                                               | Description                                                                                           |
|-------------|----------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| `block_ids` | A vector of [u8; 32] serialized as a single string | A list of block IDs in reverse chronological order, the top and genesis block will always be included |
| `prune`     | bool                                               | True if we want the response to contain pruned blocks, false otherwise                                |

### Notify Response Chain Entry
Notify Response Chain Entry

ID: `2007`[^notify-response-chain-entry-id]

| Fields                        | Type                                               | Description                                    |
|-------------------------------|----------------------------------------------------|------------------------------------------------|
| `start_height`                | u64                                                | The start height of the entry                  |
| `total_height`                | u64                                                | The height of the peer's blockchain            |
| `cumulative_difficulty`       | u64                                                | The low 64 bits of the cumulative difficulty   |
| `cumulative_difficulty_top64` | u64                                                | The high 64 bits of the cumulative difficulty  |
| `m_block_ids`                 | A vector of [u8; 32] serialized as a single string | The block IDs in this entry                    |
| `m_block_weights`             | A vector of u64 serialized as a single string      | The block weights                              |
| `first_block`                 | bytes (epee string)                                | The header of the first block in `m_block_ids` |

### Notify New Fluffy Block
Notify New Fluffy Block

ID: `2008`[^notify-new-fluffy-block-id]

| Fields                      | Type                                                            | Description                           |
| --------------------------- | --------------------------------------------------------------- | ------------------------------------- |
| `b`                         | [Block Complete Entry](../common_types.md#block-complete-entry) | The block, may or may not contain txs |
| `current_blockchain_height` | u64                                                             | The current chain height              |

### Notify Request Fluffy Missing Tx
Notify Request Fluffy Missing Tx

ID: `2009`[^notify-request-fluffy-missing-tx-id]

| Fields                      | Type                                          | Description                                |
|-----------------------------|-----------------------------------------------|--------------------------------------------|
| `block_hash`                | [u8; 32] serialized as a string               | The block hash txs are needed from         |
| `current_blockchain_height` | u64                                           | The current chain height                   |
| `missing_tx_indices`        | A vector of u64 serialized as a single string | The indices of the needed txs in the block |

### Notify Get Txpool Compliment
Notify Get Txpool Compliment

ID: `2010`[^notify-get-txpool-compliment-id]

| Fields   | Type                                        | Description            |
| -------- | ------------------------------------------- | ---------------------- |
| `hashes` | A vector of [u8; 32] serialized as a string | The current txpool txs |

---

[^notify-new-block-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L174>

[^notify-new-transactions-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L194>

[^notify-request-get-objects-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L215>

[^notify-response-get-objects-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L232>

[^notify-request-chain-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L274>

[^notify-response-chain-entry-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L291>

[^notify-new-fluffy-block-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L324>

[^notify-request-fluffy-missing-tx-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L344>

[^notify-get-txpool-compliment-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L366>

# Common P2P Types
Common P2P Types

This chapter contains definitions of types used in multiple P2P messages.

### Support Flags
Support Flags

Support flags specify any protocol extensions the peer supports, currently only the first bit is used:

`FLUFFY_BLOCKS = 1` - for if the peer supports receiving fluffy blocks.

### Basic Node Data [^b-n-d] { #basic-node-data }
Basic Node Data [^b-n-d] { #basic-node-data }

| Fields                 | Type                                  | Description                                                                               |
|------------------------|---------------------------------------|-------------------------------------------------------------------------------------------|
| `network_id`           | A UUID (epee string)                  | A fixed constant value for a specific network (mainnet,testnet,stagenet)                  |
| `my_port`              | u32                                   | The peer's inbound port, if the peer does not want inbound connections this should be `0` |
| `rpc_port`             | u16                                   | The peer's RPC port, if the peer does not want inbound connections this should be `0`     |
| `rpc_credits_per_hash` | u32                                   | States how much it costs to use this node in credits per hashes, `0` being free           |
| `peer_id`              | u64                                   | A fixed ID for the node, set to 1 for anonymity networks                                  |
| `support_flags`        | [support flags](#support-flags) (u32) | Specifies any protocol extensions the peer supports                                       |

### Core Sync Data [^c-s-d] { #core-sync-data }
Core Sync Data [^c-s-d] { #core-sync-data }

| Fields                        | Type                   | Description                                                   |
|-------------------------------|------------------------|---------------------------------------------------------------|
| `current_height`              | u64                    | The current chain height                                      |
| `cumulative_difficulty`       | u64                    | The low 64 bits of the cumulative difficulty                  |
| `cumulative_difficulty_top64` | u64                    | The high 64 bits of the cumulative difficulty                 |
| `top_id`                      | [u8; 32] (epee string) | The hash of the top block                                     |
| `top_version`                 | u8                     | The hardfork version of the top block                         |
| `pruning_seed`                | u32                    | THe pruning seed of the node, `0` if the node does no pruning |

### Network Address [^network-addr] { #network-address }
Network Address [^network-addr] { #network-address }

Network addresses are serialized differently than other types, the needed fields depend on the `type` field:

| Fields | Type                                    | Description      |
| ------ | --------------------------------------- | ---------------- |
| `type` | u8                                      | The address type |
| `addr` | An object whose fields depend on `type` | The address      |

#### IPv4
IPv4

`type = 1`

| Fields   | Type | Description      |
| -------- | ---- | ---------------- |
| `m_ip`   | u32  | The IPv4 address |
| `m_port` | u16  | The port         |


#### IPv6
IPv6

`type = 2`

| Fields   | Type                   | Description      |
| -------- | ---------------------- | ---------------- |
| `addr`   | [u8; 16] (epee string) | The IPv6 address |
| `m_port` | u16                    | The port         |

#### Tor
Tor

TODO:

#### I2p
I2p

TODO:

### Peer List Entry Base [^pl-entry-base] { #peer-list-entry-base }
Peer List Entry Base [^pl-entry-base] { #peer-list-entry-base }

| Fields                 | Type                                | Description                                                                                           |
|------------------------|-------------------------------------|-------------------------------------------------------------------------------------------------------|
| `adr`                  | [Network Address](#network-address) | The address of the peer                                                                               |
| `id`                   | u64                                 | The random, self assigned, ID of this node                                                            |
| `last_seen`            | i64                                 | A field marking when this peer was last seen, although this is zeroed before sending over the network |
| `pruning_seed`         | u32                                 | This peer's pruning seed, `0` if the peer does no pruning                                             |
| `rpc_port`             | u16                                 | This node's RPC port, `0` if this peer has no public RPC port.                                        |
| `rpc_credits_per_hash` | u32                                 | States how much it costs to use this node in credits per hashes, `0` being free                       |

### Tx Blob Entry [^tb-entry] { #tx-blob-entry }
Tx Blob Entry [^tb-entry] { #tx-blob-entry }

| Fields          | Type                   | Description                             |
| --------------- | ---------------------- | --------------------------------------- |
| `blob`          | bytes (epee string)    | The pruned tx blob                      |
| `prunable_hash` | [u8; 32] (epee string) | The hash of the prunable part of the tx |

### Block Complete Entry [^bc-entry] { #block-complete-entry }
Block Complete Entry [^bc-entry] { #block-complete-entry }

| Fields         | Type                | Description                                               |
|----------------|---------------------|-----------------------------------------------------------|
| `pruned`       | bool                | True if the block is pruned, false otherwise              |
| `block`        | bytes (epee string) | The block blob                                            |
| `block_weight` | u64                 | The block's weight                                        |
| `txs`          | depends on `pruned` | The transaction blobs, the exact type depends on `pruned` |

If `pruned` is true:

`txs` is a vector of [Tx Blob Entry](#tx-blob-entry)

If `pruned` is false:

`txs` is a vector of bytes.

---

[^b-n-d]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L185>

[^c-s-d]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L250>

[^network-addr]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/contrib/epee/include/net/net_utils_base.h#L320>

[^pl-entry-base]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/p2p_protocol_defs.h#L72>

[^tb-entry]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L121>

[^bc-entry]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_defs.h#L132>

# Message Flows
Message Flows

Message flows are sets of messages sent between peers, that achieve an identifiable goal, like a handshake.
Some message flows are complex, involving many message types, whereas others are simple, requiring only 1.

The message flows here are not every possible request/response.

When documenting checks on the messages, not all checks are documented, only the ones notable. This should help
to reduce the maintenance burden.

## Different Flows
Different Flows

- [Handshakes](./message_flows/handshake.md)
- [Timed Sync](./message_flows/timed_sync.md)
- [New Block](./message_flows/new_block.md)
- [New Transactions](./message_flows/new_transactions.md)
- [Chain Sync](./message_flows/chain_sync.md)
- [Get Blocks](./message_flows/get_blocks.md)

# Handshakes
Handshakes

Handshakes are used to establish connections to peers.

## Flow
Flow

The default handshake flow is made up of the connecting peer sending a [handshake request](../levin/admin.md#handshake-request) and the
receiving peer responding with a [handshake response](../levin/admin.md#handshake-response).

It should be noted that not all other messages are banned during handshakes, for example, support flag requests and even some protocol
requests can be sent.

### Handshake Request Checks
Handshake Request Checks

The receiving peer will check:

- The `network_id` is network ID expected.[^network-id]
- The connection is an incoming connection.[^req-incoming-only]
- The peer hasn't already completed a handshake.[^double-handshake]
- If the network zone is public, then the `peer_id` must not be the same as ours.[^same-peer-id]
- The core sync data is not malformed.[^core-sync-data-checks]

### Handshake Response Checks
Handshake Response Checks

The initiating peer will check:

- The `network_id` is network ID expected.[^res-network-id]
- The number of peers in the peer list is less than `250`.[^max-peer-list-res]
- All peers in the peer list are in the same zone.[^peers-all-in-same-zone]
- The core sync data is not malformed.[^core-sync-data-checks]
- If the network zone is public, then the `peer_id` must not be the same as ours.[^same-peer-id-res]

---

[^network-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L2510>

[^req-incoming-only]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L2519>

[^double-handshake]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L2527>

[^same-peer-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L2539>

[^core-sync-data-checks]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_handler.inl#L341>

[^res-network-id]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L1164>

[^max-peer-list-res]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L2170>

[^peers-all-in-same-zone]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L2182>

[^same-peer-id-res]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L1195>

# Timed Syncs
Timed Syncs

A timed sync request is sent every 60 seconds to make sure the connection is still live.

## Flow
Flow

First the timed sync initiator will send a [timed sync request](../levin/admin.md#timed-sync-request), the receiver will then
respond with a [timed sync response](../levin/admin.md#timed-sync-response)

### Timed Sync Request Checks
Timed Sync Request Checks

- The core sync data is not malformed.[^core-sync-data-checks]


### Timed Sync Response Checks
Timed Sync Response Checks

- The core sync data is not malformed.[^core-sync-data-checks]
- The number of peers in the peer list is less than `250`.[^max-peer-list-res]
- All peers in the peer list are in the same zone.[^peers-all-in-same-zone]

---

[^core-sync-data-checks]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L2464>

[^max-peer-list-res]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L2170>

[^peers-all-in-same-zone]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/p2p/net_node.inl#L2182>

# New Block
New Block

This is used whenever a new block is to be sent to peers. Only the fluffy block flow is described here, as the other method is deprecated.

## Flow
Flow

First the peer with the new block will send a [new fluffy block](../levin/protocol.md#notify-new-fluffy-block) notification, if the receiving
peer has all the txs in the block then the flow is complete. Otherwise, the peer sends a [fluffy missing transactions request](../levin/protocol.md#notify-request-fluffy-missing-tx) 
to the first peer, the first peer will then respond with again a [new fluffy block](../levin/protocol.md#notify-new-fluffy-block) notification but
with the transactions requested.  

```bob
                          
     ,-----------.         ,----------.  
     | Initiator |         | Receiver |
     `-----+-----'         `-----+----'
           |  New Fluffy Block   |
           |-------------------->|
           |                     |
           | Missing Txs Request |
           |<- - - - - - - - - - |
           |                     |
           |  New Fluffy Block   |
           | - - - - - - - - - ->|
           |                     |
           |                     |
           V                     v
```

# New Transactions
New Transactions

Monero uses the dandelion++ protocol to pass transactions around the network, this flow just describes the actual tx passing between nodes part.

## Flow
Flow

This flow is pretty simple, the txs are put into a [new transactions](../levin/protocol.md#notify-new-transactions) notification and sent to
peers.

Hopefully in the future [this is changed](https://github.com/monero-project/monero/issues/9334).

There must be no duplicate txs in the notification.[^duplicate-txs]

---

[^duplicate-txs]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_handler.inl#L991>

# Chain Sync
Chain Sync

Chain sync is the first step in syncing a peer's blockchain, it allows a peers to find the split point in their chains and for the peer
to learn about the missing block IDs.

## Flow
Flow

The first step is for the initiating peer is to get its compact chain history. The compact chain history must be in reverse chronological
order, with the first block being the top block and the last the genesis, if the only block is the genesis then that only needs to be included
once. The blocks in the middle are not enforced to be at certain locations, however `monerod` will use the top 11 blocks and will then go power
of 2 offsets from then on, i.e. `{13, 17, 25, ...}` 

Then, with the compact history, the initiating peer will send a [request chain](../levin/protocol.md#notify-request-chain) message, the receiving
peer will then find the split point and return a [response chain entry](../levin/protocol.md#notify-response-chain-entry) message.

The `response chain entry` will contain a list of block IDs with the first being a common ancestor and the rest being the next blocks that come after
that block in the peer's chain.

### Response Checks
Response Checks

- There must be an overlapping block.[^res-overlapping-block]
- The amount of returned block IDs must be less than `25,000`.[^res-max-blocks]

---

[^res-overlapping-block]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_handler.inl#L2568>

[^res-max-blocks]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_handler.inl#L2599>

# Get Blocks
Get Blocks

The get block flow is used to download batches of blocks from a peer.

## Flow
Flow

The initiating peer needs a list of block IDs that the receiving peer has, this can be done with
the [chain sync flow](./chain_sync.md).

With a list a block IDs the initiating peer will send a [get objects request](../levin/protocol.md#notify-request-get-objects) message, the receiving
peer will then respond with [get objects response](../levin/protocol.md#notify-response-get-objects).

### Request Checks
Request Checks

- The amount of blocks must be less than `100`.[^max-block-requests] 

---

[^max-block-requests]: <https://github.com/monero-project/monero/blob/cc73fe71162d564ffda8e549b79a350bca53c454/src/cryptonote_protocol/cryptonote_protocol_handler.inl#L1089>
