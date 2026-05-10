# Daria Zhurikhina's Solution

## Step 1. Rank-1

Since the baseline already removes the TX-related interference, I tried to additionally remove the external RX interference.

According to the task description, this interference is spatially coherent, so the same source should be visible across all RX channels.

I tried using a covariance matrix for this. The logic is:

- Keep the TX-interference cancellation from the current baseline.
- Build a covariance matrix between the RX channels and decompose it into eigenvectors.
- Find the shared interference source and its projection onto each individual RX channel.
- Clean the RX signals by subtracting this shared interference.

The result was reasonably good, but still below the “Good” level:


{
  "per_channel_db": [
    7.555583692833855,
    6.72288166498266,
    8.200501718880545,
    5.560495650690724
  ],
  "average_db": 7.0098656818469465
}


## Step 2. Flexible Scaling for Rank-1

Next, I tried adding a flexible scaling coefficient to the Rank-1 component.

The idea was that the Rank-1 component might contain some useful signal, or, conversely, might not remove enough noise/interference. So I tried several scaling coefficients for the Rank-1 subtraction in the scoring band.

The result changed only slightly, so I decided not to keep this step.

{
  "per_channel_db": [
    7.5764811553959275,
    6.74395360792427,
    8.203695285478917,
    5.59015556495425
  ],
  "average_db": 7.028571403438342
}

## Step 3. Additional TX Terms

Then I noticed that the baseline uses only part of the possible combinations of the form:

tx_i ** 2 * conj(tx_j)

I added additional A/B carrier-mixing pairs with a small regression model and checked whether this improves the result.

I ran several experiments with different scaling coefficients to avoid removing useful signal and to find the best coefficient.

The best result was achieved with a coefficient around 1.10-1.15, which can be considered a good result.

{
  "per_channel_db": [
    7.9935191493546585,
    8.326248278573651,
    9.279536895551201,
    6.957786111657397
  ],
  "average_db": 8.139272608784227
}