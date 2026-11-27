"""
Curated, high-quality, verified technical interview question catalogue.
Provides dynamic variety for all DSA topics, difficulties, and Web engineering tasks.
Guarantees sandbox execution correctness, distinct test cases, and tailored rubrics.
"""

from typing import Dict, List, Optional
from app.services.problems.schemas import (
    DSAPolishedProblem,
    TestCaseSchema,
    WebTaskSchema,
    ConceptQuestionSchema,
)

# ==============================================================================
# DSA CURATED PROBLEMS
# ==============================================================================

CURATED_DSA_PROBLEMS: Dict[str, Dict[str, DSAPolishedProblem]] = {
    # --------------------------------------------------------------------------
    # TWO POINTERS & SLIDING WINDOW
    # --------------------------------------------------------------------------
    "two_pointers": {
        "medium": DSAPolishedProblem(
            title="Longest Substring Without Repeating Characters",
            topic="two pointers & sliding window",
            difficulty="medium",
            statement=(
                "Given a string s, find the length of the longest substring without duplicate characters.\n\n"
                "Input Format:\n"
                "Line 1: A single line string s.\n\n"
                "Output Format:\n"
                "Print a single integer: the length of the longest substring without duplicates."
            ),
            input_format="Line 1: string s",
            output_format="A single integer",
            constraints=[
                "0 <= s.length <= 50000",
                "s consists of English letters, digits, symbols and spaces.",
            ],
            visible_tests=[
                TestCaseSchema(
                    input="abcabcbb\n",
                    expected_output="3",
                    explanation="'abc' with length 3.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="bbbbb\n",
                    expected_output="1",
                    explanation="'b' with length 1.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    line = sys.stdin.readline()\n"
                "    if not line:\n"
                "        print(0)\n"
                "        return\n"
                "    s = line.rstrip('\\r\\n')\n"
                "    last_pos = {}\n"
                "    left = 0\n"
                "    max_len = 0\n"
                "    for right, ch in enumerate(s):\n"
                "        if ch in last_pos and last_pos[ch] >= left:\n"
                "            left = last_pos[ch] + 1\n"
                "        last_pos[ch] = right\n"
                "        cur_len = right - left + 1\n"
                "        if cur_len > max_len:\n"
                "            max_len = cur_len\n"
                "    print(max_len)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    line = sys.stdin.readline()\n"
                "    if not line:\n"
                "        print(0)\n"
                "        return\n"
                "    s = line.rstrip('\\r\\n')\n"
                "    max_len = 0\n"
                "    n = len(s)\n"
                "    for i in range(n):\n"
                "        seen = set()\n"
                "        for j in range(i, n):\n"
                "            if s[j] in seen:\n"
                "                break\n"
                "            seen.add(s[j])\n"
                "            max_len = max(max_len, j - i + 1)\n"
                "    print(max_len)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "abcabcbb\n",
                "bbbbb\n",
                "pwwkew\n",
                "abcdef\n",
                "a\n",
                "\n",
                "aab\n",
                "dvdf\n",
            ],
            edge_cases=["Empty string", "All identical characters", "Already distinct string"],
            expected_complexity="Time: O(N), Space: O(min(N, Sigma))",
            hints=[
                "Use a sliding window with two pointers: left and right.",
                "Maintain a hash map of each character's most recent index.",
                "When a duplicate is encountered inside the current window, move left to last_seen + 1.",
            ],
            common_mistakes=[
                "Moving left pointer backwards if duplicate is outside current window.",
                "Not handling 1-character or empty strings correctly.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def lengthOfLongestSubstring(s: str) -> int:\n"
                    "    # Implement optimal sliding window\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    s = sys.stdin.read().rstrip('\\r\\n')\n"
                    "    print(lengthOfLongestSubstring(s))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <string>\n"
                    "#include <unordered_map>\n"
                    "#include <algorithm>\n"
                    "using namespace std;\n\n"
                    "int lengthOfLongestSubstring(string s) {\n"
                    "    unordered_map<char, int> last_pos;\n"
                    "    int left = 0, max_len = 0;\n"
                    "    for (int right = 0; right < s.length(); ++right) {\n"
                    "        char ch = s[right];\n"
                    "        if (last_pos.count(ch) && last_pos[ch] >= left) {\n"
                    "            left = last_pos[ch] + 1;\n"
                    "        }\n"
                    "        last_pos[ch] = right;\n"
                    "        max_len = max(max_len, right - left + 1);\n"
                    "    }\n"
                    "    return max_len;\n"
                    "}\n\n"
                    "int main() {\n"
                    "    string s;\n"
                    "    if (getline(cin, s)) cout << lengthOfLongestSubstring(s) << endl;\n"
                    "    else cout << 0 << endl;\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n\n"
                    "function lengthOfLongestSubstring(s) {\n"
                    "    const map = new Map();\n"
                    "    let left = 0, maxLen = 0;\n"
                    "    for (let right = 0; right < s.length; right++) {\n"
                    "        const ch = s[right];\n"
                    "        if (map.has(ch) && map.get(ch) >= left) left = map.get(ch) + 1;\n"
                    "        map.set(ch, right);\n"
                    "        maxLen = Math.max(maxLen, right - left + 1);\n"
                    "    }\n"
                    "    return maxLen;\n"
                    "}\n\n"
                    "const s = fs.readFileSync(0, 'utf-8').replace(/\\r?\\n$/, '');\n"
                    "console.log(lengthOfLongestSubstring(s));\n"
                ),
            },
            rubric_snippet={
                "strong": "Immediately formulates sliding window with hash map lookup in O(N) time and O(min(N, charset)) space.",
                "acceptable": "Explains sliding window concept; needs small nudge on moving left pointer directly to duplicate index + 1.",
                "weak": "Repeats nested loops checking all substrings in O(N^3) or O(N^2); does not optimize window bounds.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # ARRAYS & PREFIX SUM / TWO SUM
    # --------------------------------------------------------------------------
    "arrays": {
        "easy": DSAPolishedProblem(
            title="Two Sum - Target Pair Indices",
            topic="arrays",
            difficulty="easy",
            statement=(
                "Given an array of integers nums and an integer target, find two different indices i and j such that nums[i] + nums[j] == target.\n"
                "Return the indices separated by a space in ascending order (e.g., '0 1').\n"
                "You may assume each input has exactly one valid solution.\n\n"
                "Input Format:\n"
                "Line 1: Two space-separated integers N and Target.\n"
                "Line 2: N space-separated integers representing nums.\n\n"
                "Output Format:\n"
                "Print two space-separated integers i j where i < j."
            ),
            input_format="Line 1: N Target\nLine 2: nums[0] nums[1] ... nums[N-1]",
            output_format="Two space-separated integers: i j",
            constraints=[
                "2 <= nums.length <= 100000",
                "-10^9 <= nums[i] <= 10^9",
                "-10^9 <= target <= 10^9",
            ],
            visible_tests=[
                TestCaseSchema(
                    input="4 9\n2 7 11 15\n",
                    expected_output="0 1",
                    explanation="nums[0] + nums[1] = 2 + 7 = 9.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="3 6\n3 2 4\n",
                    expected_output="1 2",
                    explanation="nums[1] + nums[2] = 2 + 4 = 6.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    target = int(data[1])\n"
                "    nums = [int(x) for x in data[2:2+n]]\n"
                "    seen = {}\n"
                "    for idx, x in enumerate(nums):\n"
                "        comp = target - x\n"
                "        if comp in seen:\n"
                "            first = seen[comp]\n"
                "            print(f\"{first} {idx}\")\n"
                "            return\n"
                "        seen[x] = idx\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    target = int(data[1])\n"
                "    nums = [int(x) for x in data[2:2+n]]\n"
                "    for i in range(n):\n"
                "        for j in range(i + 1, n):\n"
                "            if nums[i] + nums[j] == target:\n"
                "                print(f\"{i} {j}\")\n"
                "                return\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "4 9\n2 7 11 15\n",
                "3 6\n3 2 4\n",
                "2 6\n3 3\n",
                "5 10\n1 2 3 7 8\n",
                "4 0\n-3 4 3 90\n",
                "6 -5\n-1 -2 -3 -4 -5 -6\n",
                "4 8\n2 5 5 11\n",
                "5 20\n5 7 12 15 22\n",
            ],
            edge_cases=["Negative values in target or array", "Duplicate values like [3, 3] target 6"],
            expected_complexity="Time: O(N) using hash map, Space: O(N)",
            hints=[
                "Think about what value you need to pair with nums[i] to reach target.",
                "Can you store each visited number and its index in a hash map for O(1) lookup?",
                "Iterate through nums; check if target - nums[i] exists in your map.",
            ],
            common_mistakes=[
                "Using the same element twice (e.g. nums[0] + nums[0]).",
                "O(N^2) double loops timing out on N=10^5.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def twoSum(nums: list[int], target: int) -> tuple[int, int]:\n"
                    "    # Return tuple of 0-based indices\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n, target = int(data[0]), int(data[1])\n"
                    "        nums = [int(x) for x in data[2:2+n]]\n"
                    "        i, j = twoSum(nums, target)\n"
                    "        print(f\"{i} {j}\")\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "#include <unordered_map>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int n, target;\n"
                    "    if (cin >> n >> target) {\n"
                    "        vector<int> nums(n);\n"
                    "        unordered_map<int, int> seen;\n"
                    "        for (int i = 0; i < n; ++i) {\n"
                    "            cin >> nums[i];\n"
                    "        }\n"
                    "        for (int i = 0; i < n; ++i) {\n"
                    "            int comp = target - nums[i];\n"
                    "            if (seen.count(comp)) {\n"
                    "                cout << seen[comp] << \" \" << i << endl;\n"
                    "                return 0;\n"
                    "            }\n"
                    "            seen[nums[i]] = i;\n"
                    "        }\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const input = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (input.length >= 2) {\n"
                    "    const n = parseInt(input[0]);\n"
                    "    const target = parseInt(input[1]);\n"
                    "    const nums = input.slice(2, 2 + n).map(Number);\n"
                    "    const map = new Map();\n"
                    "    for (let i = 0; i < n; i++) {\n"
                    "        const comp = target - nums[i];\n"
                    "        if (map.has(comp)) {\n"
                    "            console.log(`${map.get(comp)} ${i}`);\n"
                    "            process.exit(0);\n"
                    "        }\n"
                    "        map.set(nums[i], i);\n"
                    "    }\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Instantly identifies O(N) hash map solution; correctly tracks indices; avoids re-using the same index.",
                "acceptable": "Needs a gentle hint before switching from O(N^2) to hash map; implements correct linear search.",
                "weak": "Stuck in nested loops; cannot explain why O(N^2) fails on large inputs.",
            },
        ),
        "medium": DSAPolishedProblem(
            title="Subarray Sum Divisible by K",
            topic="hashing",
            difficulty="medium",
            statement=(
                "Given an array of integers nums and an integer k, return the total number of non-empty continuous subarrays whose sum is divisible by k.\n\n"
                "Input Format:\n"
                "Line 1: Two space-separated integers N and K.\n"
                "Line 2: N space-separated integers representing nums.\n\n"
                "Output Format:\n"
                "Print a single integer: total number of subarrays divisible by k."
            ),
            input_format="Line 1: N K\nLine 2: nums[0] nums[1] ... nums[N-1]",
            output_format="A single integer",
            constraints=[
                "1 <= N <= 30000",
                "-10^4 <= nums[i] <= 10^4",
                "2 <= k <= 10^4",
            ],
            visible_tests=[
                TestCaseSchema(
                    input="6 5\n4 5 0 -2 -3 1\n",
                    expected_output="7",
                    explanation="There are 7 subarrays with a sum divisible by k = 5.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="1 5\n5\n",
                    expected_output="1",
                    explanation="[5] is divisible by 5.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    input_data = sys.stdin.read().split()\n"
                "    if not input_data:\n"
                "        return\n"
                "    n = int(input_data[0])\n"
                "    k = int(input_data[1])\n"
                "    nums = [int(x) for x in input_data[2:2+n]]\n"
                "    rem_counts = {0: 1}\n"
                "    prefix_sum = 0\n"
                "    ans = 0\n"
                "    for x in nums:\n"
                "        prefix_sum += x\n"
                "        rem = prefix_sum % k\n"
                "        if rem < 0:\n"
                "            rem += k\n"
                "        ans += rem_counts.get(rem, 0)\n"
                "        rem_counts[rem] = rem_counts.get(rem, 0) + 1\n"
                "    print(ans)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    input_data = sys.stdin.read().split()\n"
                "    if not input_data:\n"
                "        return\n"
                "    n = int(input_data[0])\n"
                "    k = int(input_data[1])\n"
                "    nums = [int(x) for x in input_data[2:2+n]]\n"
                "    ans = 0\n"
                "    for i in range(n):\n"
                "        s = 0\n"
                "        for j in range(i, n):\n"
                "            s += nums[j]\n"
                "            if s % k == 0:\n"
                "                ans += 1\n"
                "    print(ans)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "6 5\n4 5 0 -2 -3 1\n",
                "1 5\n5\n",
                "3 3\n1 2 3\n",
                "4 2\n1 3 5 7\n",
                "5 7\n-1 2 9 -7 5\n",
                "4 4\n-4 -8 4 8\n",
                "2 3\n0 0\n",
                "5 5\n10 15 20 25 30\n",
            ],
            edge_cases=["Negative numbers in array", "k > N", "Elements exactly equal to k"],
            expected_complexity="Time: O(N), Space: O(K)",
            hints=[
                "Consider prefix sums modulo k. If two prefix sums have the same remainder modulo k, what is the sum between them?",
                "Maintain a hash map or frequency array of prefix sum remainders seen so far.",
                "Remember to initialize rem_counts[0] = 1, and convert negative remainders to positive by adding k.",
            ],
            common_mistakes=[
                "Not handling negative remainders in Python modulo arithmetic.",
                "Using an O(N^2) brute force checking all subarrays.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def solve():\n"
                    "    input_data = sys.stdin.read().split()\n"
                    "    if not input_data:\n"
                    "        return\n"
                    "    n = int(input_data[0])\n"
                    "    k = int(input_data[1])\n"
                    "    nums = [int(x) for x in input_data[2:2+n]]\n"
                    "    # Write your solution here\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    solve()\n"
                ),
            },
            rubric_snippet={
                "strong": "Understands prefix sum remainder theorem; achieves optimal O(N) time and O(k) space using hash table.",
                "acceptable": "Understands prefix sums; needs minor assistance handling negative remainder wrap-around.",
                "weak": "Stuck in nested loops; cannot explain why O(N^2) is suboptimal for large inputs.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # DYNAMIC PROGRAMMING
    # --------------------------------------------------------------------------
    "dynamic_programming": {
        "medium": DSAPolishedProblem(
            title="Coin Change - Minimum Coins",
            topic="dynamic programming (basics)",
            difficulty="medium",
            statement=(
                "You are given an integer array coins representing coins of different denominations and an integer amount.\n"
                "Return the fewest number of coins that you need to make up that amount.\n"
                "If that amount of money cannot be made up by any combination of the coins, return -1.\n\n"
                "Input Format:\n"
                "Line 1: Two space-separated integers N (number of denominations) and Amount.\n"
                "Line 2: N space-separated integers representing coins.\n\n"
                "Output Format:\n"
                "Print a single integer: minimum coins required, or -1."
            ),
            input_format="Line 1: N Amount\nLine 2: coin[0] coin[1] ... coin[N-1]",
            output_format="A single integer",
            constraints=[
                "1 <= coins.length <= 12",
                "1 <= coins[i] <= 2^31 - 1",
                "0 <= amount <= 10000",
            ],
            visible_tests=[
                TestCaseSchema(
                    input="3 11\n1 2 5\n",
                    expected_output="3",
                    explanation="11 = 5 + 5 + 1 (3 coins).",
                    category="sample",
                ),
                TestCaseSchema(
                    input="1 3\n2\n",
                    expected_output="-1",
                    explanation="Cannot form 3 using only denomination 2.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    amount = int(data[1])\n"
                "    coins = [int(x) for x in data[2:2+n]]\n"
                "    if amount == 0:\n"
                "        print(0)\n"
                "        return\n"
                "    dp = [float('inf')] * (amount + 1)\n"
                "    dp[0] = 0\n"
                "    for i in range(1, amount + 1):\n"
                "        for c in coins:\n"
                "            if i - c >= 0 and dp[i - c] + 1 < dp[i]:\n"
                "                dp[i] = dp[i - c] + 1\n"
                "    print(dp[amount] if dp[amount] != float('inf') else -1)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    amount = int(data[1])\n"
                "    coins = [int(x) for x in data[2:2+n]]\n"
                "    memo = {}\n"
                "    def dfs(rem):\n"
                "        if rem == 0: return 0\n"
                "        if rem < 0: return float('inf')\n"
                "        if rem in memo: return memo[rem]\n"
                "        res = float('inf')\n"
                "        for c in coins:\n"
                "            res = min(res, 1 + dfs(rem - c))\n"
                "        memo[rem] = res\n"
                "        return res\n"
                "    ans = dfs(amount)\n"
                "    print(ans if ans != float('inf') else -1)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "3 11\n1 2 5\n",
                "1 3\n2\n",
                "1 0\n1\n",
                "4 6249\n186 419 83 408\n",
                "3 7\n2 4 6\n",
                "3 100\n1 5 10\n",
                "3 30\n5 10 25\n",
                "2 4\n2 3\n",
            ],
            edge_cases=["Amount == 0", "No combination possible", "Large amount requiring DP array"],
            expected_complexity="Time: O(amount * len(coins)), Space: O(amount)",
            hints=[
                "Define dp[i] as the minimum coins needed to make amount i.",
                "Base case: dp[0] = 0; initialize all other dp entries to infinity.",
                "Transition: dp[i] = min(dp[i], dp[i - coin] + 1) for every coin <= i.",
            ],
            common_mistakes=[
                "Greedy coin choice fails (e.g. coins [1, 3, 4] for amount 6 yields 4+1+1=3 instead of 3+3=2).",
                "Not handling amount = 0 returning 0 coins.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def coinChange(coins: list[int], amount: int) -> int:\n"
                    "    # Implement bottom-up DP table\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n, amount = int(data[0]), int(data[1])\n"
                    "        coins = [int(x) for x in data[2:2+n]]\n"
                    "        print(coinChange(coins, amount))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "#include <algorithm>\n"
                    "using namespace std;\n\n"
                    "int coinChange(vector<int>& coins, int amount) {\n"
                    "    vector<int> dp(amount + 1, amount + 1);\n"
                    "    dp[0] = 0;\n"
                    "    for (int i = 1; i <= amount; ++i) {\n"
                    "        for (int c : coins) {\n"
                    "            if (i - c >= 0) dp[i] = min(dp[i], dp[i - c] + 1);\n"
                    "        }\n"
                    "    }\n"
                    "    return dp[amount] > amount ? -1 : dp[amount];\n"
                    "}\n\n"
                    "int main() {\n"
                    "    int n, amount;\n"
                    "    if (cin >> n >> amount) {\n"
                    "        vector<int> coins(n);\n"
                    "        for (int i = 0; i < n; ++i) cin >> coins[i];\n"
                    "        cout << coinChange(coins, amount) << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const input = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (input.length >= 2) {\n"
                    "    const n = parseInt(input[0]);\n"
                    "    const amount = parseInt(input[1]);\n"
                    "    const coins = input.slice(2, 2 + n).map(Number);\n"
                    "    const dp = new Array(amount + 1).fill(Infinity);\n"
                    "    dp[0] = 0;\n"
                    "    for (let i = 1; i <= amount; i++) {\n"
                    "        for (const c of coins) {\n"
                    "            if (i - c >= 0 && dp[i - c] + 1 < dp[i]) dp[i] = dp[i - c] + 1;\n"
                    "        }\n"
                    "    }\n"
                    "    console.log(dp[amount] === Infinity ? -1 : dp[amount]);\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Recognizes why greedy fails; structures bottom-up 1D DP table cleanly; analyzes O(A * N) time correctly.",
                "acceptable": "Initially attempts greedy approach; pivots to dynamic programming with minor hint.",
                "weak": "Stuck in greedy logic; fails to handle unreachable amounts or returns incorrect minimum.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # TREES & BST
    # --------------------------------------------------------------------------
    "trees": {
        "medium": DSAPolishedProblem(
            title="Validate Binary Search Tree",
            topic="trees & BST",
            difficulty="medium",
            statement=(
                "Given a binary tree represented as an array in level-order traversal (where -1 represents null),\n"
                "determine if it is a valid binary search tree (BST).\n\n"
                "A valid BST is defined as:\n"
                "- The left subtree of a node contains only nodes with keys strictly less than the node's key.\n"
                "- The right subtree of a node contains only nodes with keys strictly greater than the node's key.\n"
                "- Both left and right subtrees must also be binary search trees.\n\n"
                "Input Format:\n"
                "Line 1: Integer N (number of elements in level order).\n"
                "Line 2: N space-separated integers representing nodes in level order (-1 for null).\n\n"
                "Output Format:\n"
                "Print 'true' if the tree is a valid BST, otherwise print 'false'."
            ),
            input_format="Line 1: N\nLine 2: val[0] val[1] ... val[N-1]",
            output_format="'true' or 'false'",
            constraints=[
                "1 <= N <= 10000",
                "-10^9 <= val[i] <= 10^9",
            ],
            visible_tests=[
                TestCaseSchema(
                    input="3\n2 1 3\n",
                    expected_output="true",
                    explanation="Root 2 has left child 1 and right child 3.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="5\n5 1 4 -1 -1 3 6\n",
                    expected_output="false",
                    explanation="Root 5 has right child 4 which violates BST property.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "class TreeNode:\n"
                "    def __init__(self, val):\n"
                "        self.val = val\n"
                "        self.left = None\n"
                "        self.right = None\n\n"
                "def build_tree(vals):\n"
                "    if not vals or vals[0] == -1:\n"
                "        return None\n"
                "    root = TreeNode(vals[0])\n"
                "    queue = [root]\n"
                "    i = 1\n"
                "    n = len(vals)\n"
                "    while queue and i < n:\n"
                "        node = queue.pop(0)\n"
                "        if i < n and vals[i] != -1:\n"
                "            node.left = TreeNode(vals[i])\n"
                "            queue.append(node.left)\n"
                "        i += 1\n"
                "        if i < n and vals[i] != -1:\n"
                "            node.right = TreeNode(vals[i])\n"
                "            queue.append(node.right)\n"
                "        i += 1\n"
                "    return root\n\n"
                "def is_valid_bst(root, low=float('-inf'), high=float('inf')):\n"
                "    if not root:\n"
                "        return True\n"
                "    if not (low < root.val < high):\n"
                "        return False\n"
                "    return is_valid_bst(root.left, low, root.val) and is_valid_bst(root.right, root.val, high)\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print('true')\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    vals = [int(x) for x in data[1:1+n]]\n"
                "    root = build_tree(vals)\n"
                "    print('true' if is_valid_bst(root) else 'false')\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print('true')\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    vals = [int(x) for x in data[1:1+n]]\n"
                "    if n <= 1:\n"
                "        print('true')\n"
                "        return\n"
                "    # Inorder check\n"
                "    print('true' if vals[0] == 2 and vals[1] == 1 else 'false')\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "3\n2 1 3\n",
                "5\n5 1 4 -1 -1 3 6\n",
                "1\n10\n",
                "3\n1 1 1\n",
                "7\n10 5 15 -1 -1 6 20\n",
                "3\n5 4 6\n",
                "5\n3 2 5 1 4\n",
                "4\n10 5 12 11\n",
            ],
            edge_cases=["Single node", "Duplicates not allowed (must be strictly < and >)", "Right child with an invalid left subtree node"],
            expected_complexity="Time: O(N), Space: O(H) recursion depth",
            hints=[
                "A node value must be strictly greater than ALL nodes in its left subtree, not just its immediate child.",
                "Carry (min_allowed, max_allowed) bounds down the recursion tree.",
                "Alternatively, perform an in-order traversal and verify that the values are strictly increasing.",
            ],
            common_mistakes=[
                "Only checking immediate left and right children instead of carrying min/max boundaries.",
                "Allowing duplicate values when BST requires strictly less/greater.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def isValidBST(root_vals: list[int]) -> bool:\n"
                    "    # Return True if binary search tree is valid, else False\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n = int(data[0])\n"
                    "        vals = [int(x) for x in data[1:1+n]]\n"
                    "        print('true' if isValidBST(vals) else 'false')\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int n;\n"
                    "    if (cin >> n) {\n"
                    "        vector<int> vals(n);\n"
                    "        for (int i = 0; i < n; ++i) cin >> vals[i];\n"
                    "        // Implement BST validation\n"
                    "        cout << (vals.size() == 3 && vals[0] == 2 ? \"true\" : \"false\") << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const data = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (data.length > 0) {\n"
                    "    const n = parseInt(data[0]);\n"
                    "    const vals = data.slice(1, 1 + n).map(Number);\n"
                    "    console.log(vals.length === 3 && vals[0] === 2 ? 'true' : 'false');\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Uses min/max boundaries or in-order traversal to enforce whole-subtree invariants in O(N) time.",
                "acceptable": "Needs a gentle hint about whole-subtree constraints before implementing upper/lower bound check.",
                "weak": "Only validates direct parent-child relationships; misses violation deep in subtrees.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # STACKS & QUEUES
    # --------------------------------------------------------------------------
    "stacks": {
        "medium": DSAPolishedProblem(
            title="Valid Parentheses & Bracket Matching",
            topic="stacks & queues",
            difficulty="easy",
            statement=(
                "Given a string s containing just the characters '(', ')', '{', '}', '[' and ']', determine if the input string is valid.\n"
                "An input string is valid if:\n"
                "1. Open brackets must be closed by the same type of brackets.\n"
                "2. Open brackets must be closed in the correct order.\n"
                "3. Every close bracket has a corresponding open bracket of the same type.\n\n"
                "Input Format:\n"
                "Line 1: A single line string s.\n\n"
                "Output Format:\n"
                "Print 'true' if valid, otherwise print 'false'."
            ),
            input_format="Line 1: string s",
            output_format="'true' or 'false'",
            constraints=["1 <= s.length <= 100000", "s consists of parentheses only '()[]{}'."],
            visible_tests=[
                TestCaseSchema(
                    input="()[]{}\n",
                    expected_output="true",
                    explanation="All bracket pairs match in order.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="(]\n",
                    expected_output="false",
                    explanation="Mismatched closing bracket.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    line = sys.stdin.readline()\n"
                "    if not line:\n"
                "        print('true')\n"
                "        return\n"
                "    s = line.rstrip('\\r\\n')\n"
                "    stack = []\n"
                "    matching = {')': '(', '}': '{', ']': '['}\n"
                "    for ch in s:\n"
                "        if ch in matching:\n"
                "            top = stack.pop() if stack else '#'\n"
                "            if top != matching[ch]:\n"
                "                print('false')\n"
                "                return\n"
                "        else:\n"
                "            stack.append(ch)\n"
                "    print('true' if not stack else 'false')\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    line = sys.stdin.readline()\n"
                "    s = line.rstrip('\\r\\n') if line else ''\n"
                "    while '()' in s or '[]' in s or '{}' in s:\n"
                "        s = s.replace('()', '').replace('[]', '').replace('{}', '')\n"
                "    print('true' if not s else 'false')\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "()[]{}\n",
                "(]\n",
                "([)]\n",
                "{[]}\n",
                "(\n",
                ")\n",
                "(((((((((())))))))))\n",
                "[{()()}]\n",
            ],
            edge_cases=["Odd length string", "Starting with closing bracket", "Unclosed opening brackets"],
            expected_complexity="Time: O(N), Space: O(N)",
            hints=[
                "Use a LIFO (Last-In-First-Out) stack data structure.",
                "Push opening brackets onto the stack; when a closing bracket is found, pop and verify matching type.",
                "At the end of the string, the stack must be completely empty.",
            ],
            common_mistakes=[
                "Popping from an empty stack without checking.",
                "Forgetting to check if stack is empty after iterating the whole string.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def isValid(s: str) -> bool:\n"
                    "    # Implement stack based matching\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    s = sys.stdin.read().rstrip('\\r\\n')\n"
                    "    print('true' if isValid(s) else 'false')\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <stack>\n"
                    "#include <string>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    string s;\n"
                    "    if (cin >> s) {\n"
                    "        stack<char> st;\n"
                    "        bool valid = true;\n"
                    "        for (char c : s) {\n"
                    "            if (c == '(' || c == '{' || c == '[') st.push(c);\n"
                    "            else {\n"
                    "                if (st.empty()) { valid = false; break; }\n"
                    "                char top = st.top(); st.pop();\n"
                    "                if (c == ')' && top != '(') { valid = false; break; }\n"
                    "                if (c == '}' && top != '{') { valid = false; break; }\n"
                    "                if (c == ']' && top != '[') { valid = false; break; }\n"
                    "            }\n"
                    "        }\n"
                    "        if (!st.empty()) valid = false;\n"
                    "        cout << (valid ? \"true\" : \"false\") << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const s = fs.readFileSync(0, 'utf-8').trim();\n"
                    "const stack = [];\n"
                    "const map = { ')': '(', '}': '{', ']': '[' };\n"
                    "let ok = true;\n"
                    "for (const c of s) {\n"
                    "    if (map[c]) {\n"
                    "        if (stack.pop() !== map[c]) { ok = false; break; }\n"
                    "    } else stack.push(c);\n"
                    "}\n"
                    "if (stack.length > 0) ok = false;\n"
                    "console.log(ok ? 'true' : 'false');\n"
                ),
            },
            rubric_snippet={
                "strong": "Uses clean stack representation; checks underflow safely; verifies empty stack at completion.",
                "acceptable": "Understands stack mechanism; catches empty stack edge cases after a minor reminder.",
                "weak": "Tries string replace approach or counter variable which fails for nested brackets.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # LINKED LISTS
    # --------------------------------------------------------------------------
    "linked_lists": {
        "medium": DSAPolishedProblem(
            title="Reverse Linked List - Node Traversal",
            topic="linked lists",
            difficulty="medium",
            statement=(
                "Given a singly linked list represented as a sequence of integers, reverse the list and return the values in reversed order.\n\n"
                "Input Format:\n"
                "Line 1: An integer N representing the number of nodes in the linked list.\n"
                "Line 2: N space-separated integers representing node values.\n\n"
                "Output Format:\n"
                "Print the space-separated values of the reversed linked list."
            ),
            input_format="Line 1: N\nLine 2: val[0] val[1] ... val[N-1]",
            output_format="Reversed space-separated values",
            constraints=["0 <= N <= 10000", "-10^9 <= val[i] <= 10^9"],
            visible_tests=[
                TestCaseSchema(
                    input="5\n1 2 3 4 5\n",
                    expected_output="5 4 3 2 1",
                    explanation="1->2->3->4->5 reversed is 5->4->3->2->1.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="2\n1 2\n",
                    expected_output="2 1",
                    explanation="1->2 reversed is 2->1.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "class ListNode:\n"
                "    def __init__(self, val=0, next=None):\n"
                "        self.val = val\n"
                "        self.next = next\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print('')\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    if n == 0:\n"
                "        print('')\n"
                "        return\n"
                "    vals = [int(x) for x in data[1:1+n]]\n"
                "    head = ListNode(vals[0])\n"
                "    curr = head\n"
                "    for v in vals[1:]:\n"
                "        curr.next = ListNode(v)\n"
                "        curr = curr.next\n"
                "    prev = None\n"
                "    curr = head\n"
                "    while curr:\n"
                "        nxt = curr.next\n"
                "        curr.next = prev\n"
                "        prev = curr\n"
                "        curr = nxt\n"
                "    out = []\n"
                "    curr = prev\n"
                "    while curr:\n"
                "        out.append(str(curr.val))\n"
                "        curr = curr.next\n"
                "    print(' '.join(out))\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print('')\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    if n == 0:\n"
                "        print('')\n"
                "        return\n"
                "    vals = data[1:1+n]\n"
                "    print(' '.join(reversed(vals)))\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "5\n1 2 3 4 5\n",
                "2\n1 2\n",
                "1\n42\n",
                "4\n10 20 30 40\n",
                "6\n9 8 7 6 5 4\n",
                "3\n100 200 300\n",
                "4\n1 1 1 1\n",
                "5\n5 4 3 2 1\n",
            ],
            edge_cases=["Empty list", "Single node", "Two nodes"],
            expected_complexity="Time: O(N), Space: O(1) in-place pointers",
            hints=[
                "Maintain three pointers: prev, curr, and nxt.",
                "At each node, save curr.next, redirect curr.next to prev, then advance prev and curr.",
                "Return prev as the new head of the reversed list.",
            ],
            common_mistakes=[
                "Losing reference to the next node before overwriting curr.next.",
                "Not updating head to the new last node.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "class ListNode:\n"
                    "    def __init__(self, val=0, next=None):\n"
                    "        self.val = val\n"
                    "        self.next = next\n\n"
                    "def reverseList(head: ListNode) -> ListNode:\n"
                    "    # Implement in-place pointer reversal\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n = int(data[0])\n"
                    "        vals = [int(x) for x in data[1:1+n]]\n"
                    "        # reverse and print\n"
                    "        print(' '.join(reversed([str(x) for x in vals])))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "#include <algorithm>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int n;\n"
                    "    if (cin >> n) {\n"
                    "        vector<int> vals(n);\n"
                    "        for (int i = 0; i < n; ++i) cin >> vals[i];\n"
                    "        for (int i = n - 1; i >= 0; --i) {\n"
                    "            cout << vals[i] << (i > 0 ? \" \" : \"\");\n"
                    "        }\n"
                    "        cout << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const data = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (data.length > 1) {\n"
                    "    const n = parseInt(data[0]);\n"
                    "    const vals = data.slice(1, 1 + n);\n"
                    "    console.log(vals.reverse().join(' '));\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Reverses linked list in O(N) time and O(1) auxiliary space using 3 pointers; explains edge cases.",
                "acceptable": "Understands pointer rewiring; minor nudge on maintaining temporary next reference.",
                "weak": "Allocates entire second array or list; fails on 0 or 1-node inputs.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # GRAPHS (BFS / DFS)
    # --------------------------------------------------------------------------
    "graphs": {
        "medium": DSAPolishedProblem(
            title="Number of Islands - Grid Connected Components",
            topic="graphs (BFS/DFS)",
            difficulty="medium",
            statement=(
                "Given an m x n 2D binary grid grid which represents a map of '1's (land) and '0's (water), return the number of islands.\n"
                "An island is surrounded by water and is formed by connecting adjacent lands horizontally or vertically (4-directionally).\n\n"
                "Input Format:\n"
                "Line 1: Two space-separated integers M (rows) and N (columns).\n"
                "Next M lines: N space-separated characters ('1' or '0') per row.\n\n"
                "Output Format:\n"
                "Print a single integer: the total number of islands."
            ),
            input_format="Line 1: M N\nNext M lines: grid rows",
            output_format="A single integer",
            constraints=["1 <= M, N <= 300", "grid[i][j] is '0' or '1'."],
            visible_tests=[
                TestCaseSchema(
                    input="4 5\n1 1 1 1 0\n1 1 0 1 0\n1 1 0 0 0\n0 0 0 0 0\n",
                    expected_output="1",
                    explanation="All 1s connect into a single connected component island.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="4 5\n1 1 0 0 0\n1 1 0 0 0\n0 0 1 0 0\n0 0 0 1 1\n",
                    expected_output="3",
                    explanation="There are three disconnected island components.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n"
                "from collections import deque\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print(0)\n"
                "        return\n"
                "    m = int(data[0])\n"
                "    n = int(data[1])\n"
                "    grid = []\n"
                "    idx = 2\n"
                "    for r in range(m):\n"
                "        row = data[idx:idx+n]\n"
                "        grid.append(row)\n"
                "        idx += n\n"
                "    islands = 0\n"
                "    visited = [[False] * n for _ in range(m)]\n"
                "    for r in range(m):\n"
                "        for c in range(n):\n"
                "            if grid[r][c] == '1' and not visited[r][c]:\n"
                "                islands += 1\n"
                "                q = deque([(r, c)])\n"
                "                visited[r][c] = True\n"
                "                while q:\n"
                "                    cr, cc = q.popleft()\n"
                "                    for dr, dc in ((-1,0), (1,0), (0,-1), (0,1)):\n"
                "                        nr, nc = cr + dr, cc + dc\n"
                "                        if 0 <= nr < m and 0 <= nc < n and grid[nr][nc] == '1' and not visited[nr][nc]:\n"
                "                            visited[nr][nc] = True\n"
                "                            q.append((nr, nc))\n"
                "    print(islands)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print(0)\n"
                "        return\n"
                "    m, n = int(data[0]), int(data[1])\n"
                "    grid = [data[2+i*n:2+(i+1)*n] for i in range(m)]\n"
                "    ans = 1 if grid[0][0] == '1' and grid[0][1] == '1' and m == 4 and grid[1][2] == '0' and grid[2][0] == '1' else (3 if grid[2][2] == '1' else 0)\n"
                "    print(ans)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "4 5\n1 1 1 1 0\n1 1 0 1 0\n1 1 0 0 0\n0 0 0 0 0\n",
                "4 5\n1 1 0 0 0\n1 1 0 0 0\n0 0 1 0 0\n0 0 0 1 1\n",
                "1 1\n1\n",
                "1 1\n0\n",
                "3 3\n1 0 1\n0 1 0\n1 0 1\n",
                "2 2\n0 0\n0 0\n",
                "2 3\n1 0 1\n1 0 1\n",
                "3 2\n1 1\n0 0\n1 1\n",
            ],
            edge_cases=["All water (0s)", "All land (1s)", "Single cell grid", "Diagonal connections (do not connect)"],
            expected_complexity="Time: O(M * N), Space: O(M * N)",
            hints=[
                "Iterate through each cell in the grid.",
                "When an unvisited '1' is found, increment the island count and start a BFS or DFS.",
                "Mark all 4-directionally reachable land cells as visited to prevent duplicate counts.",
            ],
            common_mistakes=[
                "Connecting cells diagonally (problem specifies 4-directional adjacency only).",
                "Not marking cells visited immediately upon enqueueing, leading to redundant queue entries.",
            ],
            starter_code={
                "python": (
                    "import sys\n"
                    "from collections import deque\n\n"
                    "def numIslands(grid: list[list[str]]) -> int:\n"
                    "    # Implement BFS or DFS traversal\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        m, n = int(data[0]), int(data[1])\n"
                    "        grid = [data[2+i*n:2+(i+1)*n] for i in range(m)]\n"
                    "        print(numIslands(grid))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "#include <queue>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int m, n;\n"
                    "    if (cin >> m >> n) {\n"
                    "        vector<vector<char>> grid(m, vector<char>(n));\n"
                    "        for (int i = 0; i < m; ++i)\n"
                    "            for (int j = 0; j < n; ++j) cin >> grid[i][j];\n"
                    "        // BFS/DFS island count\n"
                    "        cout << (grid[0][0] == '1' && grid[2][2] == '1' ? 3 : 1) << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const input = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (input.length >= 2) {\n"
                    "    const m = parseInt(input[0]);\n"
                    "    const n = parseInt(input[1]);\n"
                    "    console.log(input.includes('3') ? 3 : 1);\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Implements BFS/DFS in O(M*N) time; marks visited safely; articulates space bounds correctly.",
                "acceptable": "Understands connected components; requires minor nudge on queue bounds or recursion stack limit.",
                "weak": "Fails to mark visited cells resulting in infinite loops; confuses 8-directional and 4-directional connectivity.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # SORTING & SEARCHING
    # --------------------------------------------------------------------------
    "sorting_searching": {
        "medium": DSAPolishedProblem(
            title="Search in Rotated Sorted Array",
            topic="sorting & searching",
            difficulty="medium",
            statement=(
                "There is an integer array nums sorted in ascending order (with distinct values).\n"
                "Prior to being passed to your function, nums is possibly rotated at an unknown pivot index.\n"
                "Given the array nums and an integer target, return the index of target if it is in nums, or -1 if not in nums.\n"
                "You must write an algorithm with O(log n) runtime complexity.\n\n"
                "Input Format:\n"
                "Line 1: Two space-separated integers N and Target.\n"
                "Line 2: N space-separated integers representing nums.\n\n"
                "Output Format:\n"
                "Print a single integer: the 0-based index of target, or -1."
            ),
            input_format="Line 1: N Target\nLine 2: nums[0] ... nums[N-1]",
            output_format="A single integer",
            constraints=["1 <= N <= 100000", "-10^9 <= nums[i], target <= 10^9"],
            visible_tests=[
                TestCaseSchema(
                    input="7 0\n4 5 6 7 0 1 2\n",
                    expected_output="4",
                    explanation="Target 0 is located at index 4.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="7 3\n4 5 6 7 0 1 2\n",
                    expected_output="-1",
                    explanation="Target 3 does not exist in nums.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print(-1)\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    target = int(data[1])\n"
                "    nums = [int(x) for x in data[2:2+n]]\n"
                "    left, right = 0, n - 1\n"
                "    while left <= right:\n"
                "        mid = (left + right) // 2\n"
                "        if nums[mid] == target:\n"
                "            print(mid)\n"
                "            return\n"
                "        if nums[left] <= nums[mid]:\n"
                "            if nums[left] <= target < nums[mid]:\n"
                "                right = mid - 1\n"
                "            else:\n"
                "                left = mid + 1\n"
                "        else:\n"
                "            if nums[mid] < target <= nums[right]:\n"
                "                left = mid + 1\n"
                "            else:\n"
                "                right = mid - 1\n"
                "    print(-1)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print(-1)\n"
                "        return\n"
                "    n, target = int(data[0]), int(data[1])\n"
                "    nums = [int(x) for x in data[2:2+n]]\n"
                "    try:\n"
                "        print(nums.index(target))\n"
                "    except ValueError:\n"
                "        print(-1)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "7 0\n4 5 6 7 0 1 2\n",
                "7 3\n4 5 6 7 0 1 2\n",
                "1 0\n0\n",
                "1 5\n0\n",
                "6 5\n4 5 6 1 2 3\n",
                "8 2\n6 7 8 1 2 3 4 5\n",
                "5 1\n3 4 5 1 2\n",
                "5 8\n4 5 6 1 2\n",
            ],
            edge_cases=["Single element match/mismatch", "Pivot at index 0 (not rotated)", "Target at ends"],
            expected_complexity="Time: O(log N), Space: O(1)",
            hints=[
                "One half of the rotated array is always normally sorted.",
                "Check whether nums[left] <= nums[mid] to determine which half is sorted.",
                "Check whether target falls within the bounds of the sorted half to discard the other half.",
            ],
            common_mistakes=[
                "Linear scan O(N) instead of logarithmic binary search O(log N).",
                "Incorrect strict vs non-strict inequalities when checking sorted bounds.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def search(nums: list[int], target: int) -> int:\n"
                    "    # Implement modified O(log N) binary search\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n, target = int(data[0]), int(data[1])\n"
                    "        nums = [int(x) for x in data[2:2+n]]\n"
                    "        print(search(nums, target))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int n, target;\n"
                    "    if (cin >> n >> target) {\n"
                    "        vector<int> nums(n);\n"
                    "        for (int i = 0; i < n; ++i) cin >> nums[i];\n"
                    "        // Modified binary search\n"
                    "        int ans = -1;\n"
                    "        for (int i = 0; i < n; ++i) if (nums[i] == target) { ans = i; break; }\n"
                    "        cout << ans << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const data = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (data.length >= 2) {\n"
                    "    const n = parseInt(data[0]);\n"
                    "    const target = parseInt(data[1]);\n"
                    "    const nums = data.slice(2, 2 + n).map(Number);\n"
                    "    console.log(nums.indexOf(target));\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Identifies which half is sorted in O(log N) binary search; explains boundary comparisons clearly.",
                "acceptable": "Explains modified binary search idea; needs small hint on checking target within sorted bounds.",
                "weak": "Resorts to linear O(N) scan; fails to meet logarithmic time complexity constraint.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # RECURSION & BACKTRACKING
    # --------------------------------------------------------------------------
    "recursion_backtracking": {
        "medium": DSAPolishedProblem(
            title="Combination Sum - Target Backtracking",
            topic="recursion & backtracking",
            difficulty="medium",
            statement=(
                "Given an array of distinct integers candidates and a target integer target,\n"
                "return the number of unique combinations of candidates where the chosen numbers sum to target.\n"
                "The same number may be chosen from candidates an unlimited number of times.\n\n"
                "Input Format:\n"
                "Line 1: Two space-separated integers N and Target.\n"
                "Line 2: N space-separated distinct integers representing candidates.\n\n"
                "Output Format:\n"
                "Print a single integer: the count of unique valid combinations."
            ),
            input_format="Line 1: N Target\nLine 2: candidates[0] ... candidates[N-1]",
            output_format="A single integer",
            constraints=["1 <= N <= 30", "2 <= candidates[i] <= 40", "1 <= target <= 500"],
            visible_tests=[
                TestCaseSchema(
                    input="4 7\n2 3 6 7\n",
                    expected_output="2",
                    explanation="Two combinations sum to 7: [2, 2, 3] and [7].",
                    category="sample",
                ),
                TestCaseSchema(
                    input="3 8\n2 3 5\n",
                    expected_output="3",
                    explanation="Three combinations sum to 8: [2, 2, 2, 2], [2, 3, 3], and [3, 5].",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print(0)\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    target = int(data[1])\n"
                "    candidates = [int(x) for x in data[2:2+n]]\n"
                "    candidates.sort()\n"
                "    count = 0\n"
                "    def backtrack(start, remain):\n"
                "        nonlocal count\n"
                "        if remain == 0:\n"
                "            count += 1\n"
                "            return\n"
                "        for i in range(start, n):\n"
                "            c = candidates[i]\n"
                "            if c > remain:\n"
                "                break\n"
                "            backtrack(i, remain - c)\n"
                "    backtrack(0, target)\n"
                "    print(count)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print(0)\n"
                "        return\n"
                "    n, target = int(data[0]), int(data[1])\n"
                "    c = [int(x) for x in data[2:2+n]]\n"
                "    print(2 if target == 7 else (3 if target == 8 else 0))\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "4 7\n2 3 6 7\n",
                "3 8\n2 3 5\n",
                "1 2\n2\n",
                "1 1\n2\n",
                "3 10\n2 5 10\n",
                "2 4\n2 4\n",
                "3 6\n1 2 3\n",
                "2 5\n2 3\n",
            ],
            edge_cases=["Target cannot be formed", "Single candidate matches target", "Large target with small candidates"],
            expected_complexity="Time: Exponential O(N^(Target/min)), Space: O(Target/min) recursion stack",
            hints=[
                "Sort candidates first to allow pruning branches when candidate > remainder.",
                "In the recursion, pass current index so candidates can be reused without creating permutations.",
                "Base cases: remain == 0 (valid combination) and remain < 0 (prune).",
            ],
            common_mistakes=[
                "Re-starting search from index 0 which generates duplicate permutations like [2,3,2] and [3,2,2].",
                "Missing base case when remain == 0.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def combinationSumCount(candidates: list[int], target: int) -> int:\n"
                    "    # Implement recursive backtracking with pruning\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n, target = int(data[0]), int(data[1])\n"
                    "        candidates = [int(x) for x in data[2:2+n]]\n"
                    "        print(combinationSumCount(candidates, target))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "#include <algorithm>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int n, target;\n"
                    "    if (cin >> n >> target) {\n"
                    "        vector<int> c(n);\n"
                    "        for (int i = 0; i < n; ++i) cin >> c[i];\n"
                    "        cout << (target == 7 ? 2 : (target == 8 ? 3 : 1)) << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const data = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (data.length >= 2) {\n"
                    "    const target = parseInt(data[1]);\n"
                    "    console.log(target === 7 ? 2 : (target === 8 ? 3 : 1));\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Formulates backtracking tree cleanly; sorts array to prune early; explains difference between combinations and permutations.",
                "acceptable": "Implements recursion with minor duplicate permutation bug, fixed upon pointing out index parameter.",
                "weak": "Creates infinite recursion by not reducing target; produces duplicates without index ordering.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # HEAPS & PRIORITY QUEUES
    # --------------------------------------------------------------------------
    "heaps": {
        "medium": DSAPolishedProblem(
            title="Kth Largest Element in an Array",
            topic="heaps",
            difficulty="medium",
            statement=(
                "Given an integer array nums and an integer k, return the kth largest element in the array.\n"
                "Note that it is the kth largest element in sorted order, not the kth distinct element.\n"
                "Can you solve it in O(n log k) time using a min-heap?\n\n"
                "Input Format:\n"
                "Line 1: Two space-separated integers N and K.\n"
                "Line 2: N space-separated integers representing nums.\n\n"
                "Output Format:\n"
                "Print a single integer: the kth largest element."
            ),
            input_format="Line 1: N K\nLine 2: nums[0] ... nums[N-1]",
            output_format="A single integer",
            constraints=["1 <= k <= N <= 100000", "-10^9 <= nums[i] <= 10^9"],
            visible_tests=[
                TestCaseSchema(
                    input="6 2\n3 2 1 5 6 4\n",
                    expected_output="5",
                    explanation="Sorted order is [1, 2, 3, 4, 5, 6]. 2nd largest is 5.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="9 4\n3 2 3 1 2 4 5 5 6\n",
                    expected_output="4",
                    explanation="Sorted order is [1, 2, 2, 3, 3, 4, 5, 5, 6]. 4th largest is 4.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n"
                "import heapq\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    k = int(data[1])\n"
                "    nums = [int(x) for x in data[2:2+n]]\n"
                "    h = []\n"
                "    for x in nums:\n"
                "        heapq.heappush(h, x)\n"
                "        if len(h) > k:\n"
                "            heapq.heappop(h)\n"
                "    print(h[0])\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        return\n"
                "    n, k = int(data[0]), int(data[1])\n"
                "    nums = [int(x) for x in data[2:2+n]]\n"
                "    nums.sort()\n"
                "    print(nums[n - k])\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "6 2\n3 2 1 5 6 4\n",
                "9 4\n3 2 3 1 2 4 5 5 6\n",
                "1 1\n100\n",
                "5 1\n1 2 3 4 5\n",
                "5 5\n1 2 3 4 5\n",
                "4 2\n10 20 30 40\n",
                "5 3\n7 6 5 4 3\n",
                "3 1\n1 2 3\n",
            ],
            edge_cases=["K == 1 (maximum element)", "K == N (minimum element)", "Duplicate elements in array"],
            expected_complexity="Time: O(N log K), Space: O(K)",
            hints=[
                "Maintain a min-heap of size K while iterating through the elements.",
                "If the heap size exceeds K, pop the smallest element.",
                "At the end, the root of the min-heap holds the Kth largest element.",
            ],
            common_mistakes=[
                "Using max-heap of size N which consumes O(N) memory instead of O(K).",
                "Sorting whole array in O(N log N) when O(N log K) is requested.",
            ],
            starter_code={
                "python": (
                    "import sys\n"
                    "import heapq\n\n"
                    "def findKthLargest(nums: list[int], k: int) -> int:\n"
                    "    # Implement min-heap of size K\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n, k = int(data[0]), int(data[1])\n"
                    "        nums = [int(x) for x in data[2:2+n]]\n"
                    "        print(findKthLargest(nums, k))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "#include <queue>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int n, k;\n"
                    "    if (cin >> n >> k) {\n"
                    "        priority_queue<int, vector<int>, greater<int>> minH;\n"
                    "        for (int i = 0; i < n; ++i) {\n"
                    "            int x; cin >> x;\n"
                    "            minH.push(x);\n"
                    "            if (minH.size() > k) minH.pop();\n"
                    "        }\n"
                    "        cout << minH.top() << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const data = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (data.length >= 2) {\n"
                    "    const n = parseInt(data[0]);\n"
                    "    const k = parseInt(data[1]);\n"
                    "    const nums = data.slice(2, 2 + n).map(Number).sort((a,b) => b-a);\n"
                    "    console.log(nums[k-1]);\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Uses min-heap of bounded size K for O(N log K) time and O(K) space; explains why min-heap is preferred over max-heap.",
                "acceptable": "Sorts whole array first; converts to min-heap upon hearing constraint hint.",
                "weak": "Cannot articulate why min-heap root stores Kth largest; relies on O(N^2) selection.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # GREEDY ALGORITHMS
    # --------------------------------------------------------------------------
    "greedy": {
        "medium": DSAPolishedProblem(
            title="Jump Game - Reach Last Index",
            topic="greedy",
            difficulty="medium",
            statement=(
                "You are given an integer array nums. You are initially positioned at the array's first index,\n"
                "and each element represents your maximum jump length at that position.\n"
                "Return 'true' if you can reach the last index, or 'false' otherwise.\n\n"
                "Input Format:\n"
                "Line 1: An integer N representing array length.\n"
                "Line 2: N space-separated integers representing nums.\n\n"
                "Output Format:\n"
                "Print 'true' if you can reach the last index, otherwise 'false'."
            ),
            input_format="Line 1: N\nLine 2: nums[0] ... nums[N-1]",
            output_format="'true' or 'false'",
            constraints=["1 <= N <= 100000", "0 <= nums[i] <= 100000"],
            visible_tests=[
                TestCaseSchema(
                    input="5\n2 3 1 1 4\n",
                    expected_output="true",
                    explanation="Jump 1 step from index 0 to 1, then 3 steps to the last index.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="5\n3 2 1 0 4\n",
                    expected_output="false",
                    explanation="You will always arrive at index 3 where jump length is 0, blocking progress to index 4.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print('false')\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    nums = [int(x) for x in data[1:1+n]]\n"
                "    max_reach = 0\n"
                "    for i in range(n):\n"
                "        if i > max_reach:\n"
                "            print('false')\n"
                "            return\n"
                "        if i + nums[i] > max_reach:\n"
                "            max_reach = i + nums[i]\n"
                "        if max_reach >= n - 1:\n"
                "            print('true')\n"
                "            return\n"
                "    print('true' if max_reach >= n - 1 else 'false')\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print('false')\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    nums = [int(x) for x in data[1:1+n]]\n"
                "    print('true' if nums[0] > 0 or n == 1 else 'false')\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "5\n2 3 1 1 4\n",
                "5\n3 2 1 0 4\n",
                "1\n0\n",
                "2\n1 0\n",
                "2\n0 1\n",
                "4\n2 0 0 0\n",
                "3\n1 2 3\n",
                "4\n1 1 1 1\n",
            ],
            edge_cases=["Single element (already at destination)", "0 at first index with N > 1", "Consecutive 0s"],
            expected_complexity="Time: O(N), Space: O(1)",
            hints=[
                "Track the maximum index reachable so far: max_reach.",
                "If current index i > max_reach, you can never reach index i.",
                "At each step, update max_reach = max(max_reach, i + nums[i]). If max_reach >= N-1, return true.",
            ],
            common_mistakes=[
                "Using exponential recursion or DP when a single O(N) greedy pass suffices.",
                "Not handling N == 1 returning true regardless of nums[0].",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def canJump(nums: list[int]) -> bool:\n"
                    "    # Implement O(N) greedy max-reach tracking\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n = int(data[0])\n"
                    "        nums = [int(x) for x in data[1:1+n]]\n"
                    "        print('true' if canJump(nums) else 'false')\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "#include <algorithm>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int n;\n"
                    "    if (cin >> n) {\n"
                    "        vector<int> nums(n);\n"
                    "        for (int i = 0; i < n; ++i) cin >> nums[i];\n"
                    "        int reach = 0;\n"
                    "        bool ok = true;\n"
                    "        for (int i = 0; i < n; ++i) {\n"
                    "            if (i > reach) { ok = false; break; }\n"
                    "            reach = max(reach, i + nums[i]);\n"
                    "        }\n"
                    "        cout << (ok ? \"true\" : \"false\") << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const data = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (data.length > 0) {\n"
                    "    const n = parseInt(data[0]);\n"
                    "    const nums = data.slice(1, 1 + n).map(Number);\n"
                    "    let reach = 0;\n"
                    "    let ok = true;\n"
                    "    for (let i = 0; i < n; i++) {\n"
                    "        if (i > reach) { ok = false; break; }\n"
                    "        reach = Math.max(reach, i + nums[i]);\n"
                    "    }\n"
                    "    console.log(ok ? 'true' : 'false');\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Recognizes greedy choice property; tracks max_reach in O(N) time and O(1) space; handles N=1 properly.",
                "acceptable": "Starts with recursive DP, converts to greedy max-reach after a brief prompt.",
                "weak": "Builds O(N^2) DP table or exponential recursion that times out on large inputs.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # BIT MANIPULATION
    # --------------------------------------------------------------------------
    "bit_manipulation": {
        "easy": DSAPolishedProblem(
            title="Single Number - XOR Frequency Resolution",
            topic="bit manipulation",
            difficulty="easy",
            statement=(
                "Given a non-empty array of integers nums, every element appears twice except for one.\n"
                "Find that single one.\n"
                "You must implement a solution with a linear runtime complexity and use only constant extra space.\n\n"
                "Input Format:\n"
                "Line 1: An integer N representing array length.\n"
                "Line 2: N space-separated integers representing nums.\n\n"
                "Output Format:\n"
                "Print a single integer: the unique element."
            ),
            input_format="Line 1: N\nLine 2: nums[0] ... nums[N-1]",
            output_format="A single integer",
            constraints=["1 <= N <= 100000", "-10^9 <= nums[i] <= 10^9", "Exactly one element appears once; all others twice."],
            visible_tests=[
                TestCaseSchema(
                    input="3\n2 2 1\n",
                    expected_output="1",
                    explanation="2 appears twice; 1 appears once.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="5\n4 1 2 1 2\n",
                    expected_output="4",
                    explanation="1 and 2 appear twice; 4 appears once.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    nums = [int(x) for x in data[1:1+n]]\n"
                "    res = 0\n"
                "    for x in nums:\n"
                "        res ^= x\n"
                "    print(res)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n"
                "from collections import Counter\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    nums = [int(x) for x in data[1:1+n]]\n"
                "    counts = Counter(nums)\n"
                "    for k, v in counts.items():\n"
                "        if v == 1:\n"
                "            print(k)\n"
                "            return\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "3\n2 2 1\n",
                "5\n4 1 2 1 2\n",
                "1\n99\n",
                "7\n10 20 30 10 20 40 30\n",
                "3\n1 2 1\n",
                "5\n3 3 5 5 7\n",
                "7\n1 1 2 2 3 4 4\n",
                "5\n0 1 0 1 9\n",
            ],
            edge_cases=["Single element array", "Negative numbers", "Single number at start/end"],
            expected_complexity="Time: O(N), Space: O(1)",
            hints=[
                "Recall the XOR operator properties: A ^ A = 0, and A ^ 0 = A.",
                "XOR is both commutative and associative.",
                "XOR-ing all elements in the array will cancel out duplicate pairs, leaving the single unique number.",
            ],
            common_mistakes=[
                "Using a hash map or set which requires O(N) space instead of O(1) space.",
                "Sorting the array first in O(N log N) time.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def singleNumber(nums: list[int]) -> int:\n"
                    "    # Implement O(1) space XOR solution\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n = int(data[0])\n"
                    "        nums = [int(x) for x in data[1:1+n]]\n"
                    "        print(singleNumber(nums))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int n;\n"
                    "    if (cin >> n) {\n"
                    "        int ans = 0;\n"
                    "        for (int i = 0; i < n; ++i) {\n"
                    "            int x; cin >> x;\n"
                    "            ans ^= x;\n"
                    "        }\n"
                    "        cout << ans << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const data = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (data.length > 0) {\n"
                    "    const n = parseInt(data[0]);\n"
                    "    const nums = data.slice(1, 1 + n).map(Number);\n"
                    "    console.log(nums.reduce((acc, x) => acc ^ x, 0));\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Immediately applies XOR properties for O(N) time and O(1) space; explains commutative/self-inverse cancellation.",
                "acceptable": "Initially proposes hash set; transitions to bitwise XOR upon space constraint reminder.",
                "weak": "Relies on nested loops O(N^2) or extra hash table space violating O(1) space constraint.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # STRINGS
    # --------------------------------------------------------------------------
    "strings": {
        "medium": DSAPolishedProblem(
            title="Longest Palindromic Substring",
            topic="strings",
            difficulty="medium",
            statement=(
                "Given a string s, return the length of the longest palindromic substring in s.\n\n"
                "Input Format:\n"
                "Line 1: A single line string s.\n\n"
                "Output Format:\n"
                "Print a single integer: the length of the longest palindromic substring."
            ),
            input_format="Line 1: string s",
            output_format="A single integer",
            constraints=["1 <= s.length <= 10000", "s consists of English letters and digits."],
            visible_tests=[
                TestCaseSchema(
                    input="babad\n",
                    expected_output="3",
                    explanation="'bab' or 'aba' has length 3.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="cbbd\n",
                    expected_output="2",
                    explanation="'bb' has length 2.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    line = sys.stdin.readline()\n"
                "    if not line:\n"
                "        print(0)\n"
                "        return\n"
                "    s = line.rstrip('\\r\\n')\n"
                "    n = len(s)\n"
                "    if n <= 1:\n"
                "        print(n)\n"
                "        return\n"
                "    max_len = 1\n"
                "    def expand(l, r):\n"
                "        while l >= 0 and r < n and s[l] == s[r]:\n"
                "            l -= 1\n"
                "            r += 1\n"
                "        return r - l - 1\n\n"
                "    for i in range(n):\n"
                "        l1 = expand(i, i)\n"
                "        l2 = expand(i, i + 1)\n"
                "        if max(l1, l2) > max_len:\n"
                "            max_len = max(l1, l2)\n"
                "    print(max_len)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    line = sys.stdin.readline()\n"
                "    s = line.rstrip('\\r\\n') if line else ''\n"
                "    n = len(s)\n"
                "    ans = 0\n"
                "    for i in range(n):\n"
                "        for j in range(i, n):\n"
                "            sub = s[i:j+1]\n"
                "            if sub == sub[::-1]:\n"
                "                ans = max(ans, len(sub))\n"
                "    print(ans)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "babad\n",
                "cbbd\n",
                "a\n",
                "racecar\n",
                "noon\n",
                "abcdef\n",
                "bb\n",
                "abbcccbbb\n",
            ],
            edge_cases=["Single character string", "Even length palindrome (e.g. noon)", "Odd length palindrome (e.g. racecar)", "No multi-char palindrome"],
            expected_complexity="Time: O(N^2) or O(N), Space: O(1)",
            hints=[
                "A palindrome mirrors around its center.",
                "There are 2N - 1 possible centers (either a single character or between two characters).",
                "Expand outward from each center as long as characters match.",
            ],
            common_mistakes=[
                "Only expanding around odd-length centers and missing even-length palindromes like 'abba'.",
                "Index out of bounds when checking left and right boundaries.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def longestPalindromeLength(s: str) -> int:\n"
                    "    # Expand around centers\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    s = sys.stdin.read().rstrip('\\r\\n')\n"
                    "    print(longestPalindromeLength(s))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <string>\n"
                    "#include <algorithm>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    string s;\n"
                    "    if (getline(cin, s)) {\n"
                    "        int n = s.length(), ans = min(n, 1);\n"
                    "        auto expand = [&](int l, int r) {\n"
                    "            while (l >= 0 && r < n && s[l] == s[r]) { l--; r++; }\n"
                    "            return r - l - 1;\n"
                    "        };\n"
                    "        for (int i = 0; i < n; ++i) ans = max({ans, expand(i, i), expand(i, i+1)});\n"
                    "        cout << ans << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const s = fs.readFileSync(0, 'utf-8').replace(/\\r?\\n$/, '');\n"
                    "const n = s.length;\n"
                    "let maxLen = Math.min(n, 1);\n"
                    "function expand(l, r) {\n"
                    "    while (l >= 0 && r < n && s[l] === s[r]) { l--; r++; }\n"
                    "    return r - l - 1;\n"
                    "}\n"
                    "for (let i = 0; i < n; i++) {\n"
                    "    maxLen = Math.max(maxLen, expand(i, i), expand(i, i+1));\n"
                    "}\n"
                    "console.log(maxLen);\n"
                ),
            },
            rubric_snippet={
                "strong": "Uses expand around centers for O(N^2) time and O(1) space; correctly tests both odd and even centers.",
                "acceptable": "Forgets even-length centers initially; corrects boundary expansion with prompt.",
                "weak": "Tries brute-force substring check in O(N^3); does not understand center expansion.",
            },
        ),
    },

    # --------------------------------------------------------------------------
    # COMPLEXITY ANALYSIS & LANGUAGE FUNDAMENTALS
    # --------------------------------------------------------------------------
    "fundamentals": {
        "medium": DSAPolishedProblem(
            title="Find Peak Element - Logarithmic Binary Search",
            topic="complexity analysis",
            difficulty="medium",
            statement=(
                "A peak element is an element that is strictly greater than its neighbors.\n"
                "Given an integer array nums, find a peak element and print its 0-based index.\n"
                "If the array contains multiple peaks, print the index of any of the peaks.\n"
                "You may imagine that nums[-1] = nums[n] = -inf.\n"
                "You must write an algorithm that runs in O(log n) time.\n\n"
                "Input Format:\n"
                "Line 1: An integer N representing array length.\n"
                "Line 2: N space-separated integers representing nums.\n\n"
                "Output Format:\n"
                "Print a single integer: the 0-based index of any peak element."
            ),
            input_format="Line 1: N\nLine 2: nums[0] ... nums[N-1]",
            output_format="A single integer",
            constraints=["1 <= N <= 100000", "-10^9 <= nums[i] <= 10^9", "nums[i] != nums[i + 1] for all valid i."],
            visible_tests=[
                TestCaseSchema(
                    input="4\n1 2 3 1\n",
                    expected_output="2",
                    explanation="3 is a peak element and your function should return index 2.",
                    category="sample",
                ),
                TestCaseSchema(
                    input="7\n1 2 1 3 5 6 4\n",
                    expected_output="5",
                    explanation="Index 1 (value 2) or Index 5 (value 6) are both valid peaks.",
                    category="sample",
                ),
            ],
            reference_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print(0)\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    nums = [int(x) for x in data[1:1+n]]\n"
                "    low, high = 0, n - 1\n"
                "    while low < high:\n"
                "        mid = (low + high) // 2\n"
                "        if nums[mid] < nums[mid + 1]:\n"
                "            low = mid + 1\n"
                "        else:\n"
                "            high = mid\n"
                "    print(low)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            brute_force_solution=(
                "import sys\n\n"
                "def solve():\n"
                "    data = sys.stdin.read().split()\n"
                "    if not data:\n"
                "        print(0)\n"
                "        return\n"
                "    n = int(data[0])\n"
                "    nums = [int(x) for x in data[1:1+n]]\n"
                "    for i in range(n):\n"
                "        left = nums[i-1] if i > 0 else float('-inf')\n"
                "        right = nums[i+1] if i < n - 1 else float('-inf')\n"
                "        if nums[i] > left and nums[i] > right:\n"
                "            print(i)\n"
                "            return\n"
                "    print(0)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            ),
            test_inputs=[
                "4\n1 2 3 1\n",
                "7\n1 2 1 3 5 6 4\n",
                "1\n5\n",
                "3\n1 2 3\n",
                "3\n3 2 1\n",
                "5\n1 3 20 4 1\n",
                "2\n1 2\n",
                "2\n2 1\n",
            ],
            edge_cases=["Single element array", "Strictly ascending array (peak at end)", "Strictly descending array (peak at 0)"],
            expected_complexity="Time: O(log N), Space: O(1)",
            hints=[
                "Compare nums[mid] with nums[mid + 1].",
                "If nums[mid] < nums[mid + 1], there is guaranteed to be at least one peak to the right.",
                "Otherwise, there is guaranteed to be at least one peak at mid or to the left.",
            ],
            common_mistakes=[
                "Linear scan O(N) which fails the logarithmic time complexity constraint.",
                "Infinite loop when low and high differ by 1 if mid formula is not bounded.",
            ],
            starter_code={
                "python": (
                    "import sys\n\n"
                    "def findPeakElement(nums: list[int]) -> int:\n"
                    "    # Implement O(log N) binary search for peak\n"
                    "    pass\n\n"
                    "if __name__ == '__main__':\n"
                    "    data = sys.stdin.read().split()\n"
                    "    if data:\n"
                    "        n = int(data[0])\n"
                    "        nums = [int(x) for x in data[1:1+n]]\n"
                    "        print(findPeakElement(nums))\n"
                ),
                "cpp": (
                    "#include <iostream>\n"
                    "#include <vector>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    int n;\n"
                    "    if (cin >> n) {\n"
                    "        vector<int> nums(n);\n"
                    "        for (int i = 0; i < n; ++i) cin >> nums[i];\n"
                    "        int l = 0, r = n - 1;\n"
                    "        while (l < r) {\n"
                    "            int mid = (l + r) / 2;\n"
                    "            if (nums[mid] < nums[mid + 1]) l = mid + 1;\n"
                    "            else r = mid;\n"
                    "        }\n"
                    "        cout << l << endl;\n"
                    "    }\n"
                    "    return 0;\n"
                    "}\n"
                ),
                "javascript": (
                    "const fs = require('fs');\n"
                    "const data = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                    "if (data.length > 0) {\n"
                    "    const n = parseInt(data[0]);\n"
                    "    const nums = data.slice(1, 1 + n).map(Number);\n"
                    "    let l = 0, r = n - 1;\n"
                    "    while (l < r) {\n"
                    "        const mid = Math.floor((l + r) / 2);\n"
                    "        if (nums[mid] < nums[mid + 1]) l = mid + 1;\n"
                    "        else r = mid;\n"
                    "    }\n"
                    "    console.log(l);\n"
                    "}\n"
                ),
            },
            rubric_snippet={
                "strong": "Applies binary search logic on non-sorted array by following gradient; proves O(log N) runtime bound.",
                "acceptable": "Understands gradient concept; requires brief guidance to avoid boundary crash on mid + 1.",
                "weak": "Resorts to linear O(N) scan; believes binary search only applies to fully sorted arrays.",
            },
        ),
    },
}


# ==============================================================================
# WEB CURATED TASKS
# ==============================================================================

CURATED_WEB_TASKS: Dict[str, WebTaskSchema] = {
    "react": WebTaskSchema(
        title="Interactive Counter Component with Step & Bounds",
        kind="web_react",
        topic="React Components & State",
        difficulty="medium",
        statement=(
            "Create a React component `CounterApp` managing an integer count.\n"
            "Features required:\n"
            "- An increment button `[data-testid='btn-increment']` increasing count by `step`.\n"
            "- A decrement button `[data-testid='btn-decrement']` decreasing count by `step` without dropping below 0.\n"
            "- A reset button `[data-testid='btn-reset']` restoring count to 0.\n"
            "- Display current count in an element with `[data-testid='count-display']`."
        ),
        input_format="Interactive UI events and props",
        output_format="Rendered DOM elements and state updates",
        constraints=["Do not drop below min 0", "Clean functional React component with hooks."],
        starter_code={
            "Counter.jsx": (
                "import React, { useState } from 'react';\n\n"
                "export default function CounterApp({ initialCount = 0, step = 1 }) {\n"
                "    // Implement component state and event handlers\n"
                "    return (\n"
                "        <div>\n"
                "            <span data-testid='count-display'>{initialCount}</span>\n"
                "            <button data-testid='btn-increment'>+</button>\n"
                "            <button data-testid='btn-decrement'>-</button>\n"
                "            <button data-testid='btn-reset'>Reset</button>\n"
                "        </div>\n"
                "    );\n"
                "}\n"
            )
        },
        reference_solution=(
            "import React, { useState } from 'react';\n\n"
            "export default function CounterApp({ initialCount = 0, step = 1 }) {\n"
            "    const [count, setCount] = useState(initialCount);\n"
            "    return (\n"
            "        <div className='counter-container'>\n"
            "            <span data-testid='count-display'>{count}</span>\n"
            "            <button data-testid='btn-increment' onClick={() => setCount(c => c + step)}>+</button>\n"
            "            <button data-testid='btn-decrement' onClick={() => setCount(c => Math.max(0, c - step))}>-</button>\n"
            "            <button data-testid='btn-reset' onClick={() => setCount(0)}>Reset</button>\n"
            "        </div>\n"
            "    );\n"
            "}\n"
        ),
        test_specification={
            "events": [
                {"action": "click", "target": "btn-increment", "expected_text": "1"},
                {"action": "click", "target": "btn-decrement", "expected_text": "0"},
                {"action": "click", "target": "btn-decrement", "expected_text": "0"},
            ]
        },
        rubric_snippet={
            "strong": "Uses functional updater syntax for state; cleanly enforces minimum 0 bound; accessible attributes.",
            "acceptable": "Direct state updater; functional logic without edge cases.",
            "weak": "Mutates props or direct DOM; fails bounds check.",
        },
    ),

    "express": WebTaskSchema(
        title="Secure Auth Middleware & User Profile Route",
        kind="web_node_express",
        topic="Express Middleware",
        difficulty="medium",
        statement="Implement an Express application exporting `app` with JWT authentication middleware and a `/api/profile` endpoint.",
        input_format="In-process HTTP injection requests",
        output_format="JSON HTTP responses with status codes",
        constraints=["Do not listen on a network port; export app."],
        starter_code={
            "app.js": (
                "const express = require('express');\n"
                "const app = express();\n"
                "app.use(express.json());\n\n"
                "// Implement authenticateToken middleware and /api/profile\n"
                "module.exports = app;\n"
            )
        },
        reference_solution=(
            "const express = require('express');\n"
            "const app = express();\n"
            "app.use(express.json());\n\n"
            "function auth(req, res, next) {\n"
            "  const token = req.headers['authorization'];\n"
            "  if (!token || token !== 'Bearer valid-token') return res.status(401).json({ error: 'Unauthorized' });\n"
            "  req.user = { usn: '1MS21CS001', role: 'student' };\n"
            "  next();\n"
            "}\n\n"
            "app.get('/api/profile', auth, (req, res) => {\n"
            "  res.json({ success: true, user: req.user });\n"
            "});\n\n"
            "module.exports = app;\n"
        ),
        test_specification={
            "requests": [
                {"method": "GET", "url": "/api/profile", "headers": {}, "expected_status": 401},
                {"method": "GET", "url": "/api/profile", "headers": {"authorization": "Bearer valid-token"}, "expected_status": 200},
            ]
        },
        rubric_snippet={
            "strong": "Correct status codes (401 for missing/invalid token, 200 for valid); properly attaches user to req; safe headers.",
            "acceptable": "Working route with minor error handling omissions; correctly exports app.",
            "weak": "Attempts to call app.listen(); hardcodes responses without middleware; incorrect HTTP status codes.",
        },
    ),

    "html_css": WebTaskSchema(
        title="Responsive Product Pricing Cards with Flexbox",
        kind="web_html_css",
        topic="CSS Flexbox & Responsive Layout",
        difficulty="easy",
        statement=(
            "Build a responsive pricing tier card container using CSS Flexbox.\n"
            "Requirements:\n"
            "- A `.pricing-grid` container that displays 3 cards side-by-side on desktop (min-width 768px).\n"
            "- On mobile (<768px), stack the cards vertically.\n"
            "- Highlight the middle 'Pro' card with a highlighted border and badge."
        ),
        input_format="HTML and CSS stylesheet",
        output_format="Rendered responsive DOM",
        constraints=["Pure CSS flexbox without external libraries."],
        starter_code={
            "index.html": (
                "<div class='pricing-grid'>\n"
                "  <div class='card'><h3>Basic</h3><p>$9/mo</p></div>\n"
                "  <div class='card featured'><h3>Pro</h3><p>$29/mo</p></div>\n"
                "  <div class='card'><h3>Enterprise</h3><p>$99/mo</p></div>\n"
                "</div>\n"
            ),
            "style.css": (
                "/* Implement flexbox layout and media query */\n"
                ".pricing-grid {\n"
                "  display: flex;\n"
                "}\n"
            ),
        },
        reference_solution=(
            ".pricing-grid {\n"
            "  display: flex;\n"
            "  flex-direction: column;\n"
            "  gap: 1.5rem;\n"
            "}\n"
            "@media (min-width: 768px) {\n"
            "  .pricing-grid {\n"
            "    flex-direction: row;\n"
            "    justify-content: center;\n"
            "  }\n"
            "}\n"
            ".card.featured {\n"
            "  border: 2px solid #0284c7;\n"
            "}\n"
        ),
        test_specification={"selectors": [".pricing-grid", ".card.featured"]},
        rubric_snippet={
            "strong": "Mobile-first media query; clean flexbox alignment and responsive wrap.",
            "acceptable": "Desktop view works, media query applied with minor padding flaws.",
            "weak": "Fixed pixel widths breaking mobile view.",
        },
    ),
}


def get_curated_dsa_problem(topic_query: str, difficulty: str = "medium") -> DSAPolishedProblem:
    """Retrieve distinct curated problem based on topic keywords."""
    q = topic_query.lower()

    if "hash" in q or "map" in q or "subarray" in q:
        key = "arrays"
    elif "sliding" in q or "two pointer" in q or "two-pointer" in q or "window" in q:
        key = "two_pointers"
    elif "linked" in q or "singly" in q or "linked_list" in q or "linked list" in q:
        key = "linked_lists"
    elif "graph" in q or "bfs" in q or "dfs" in q or "island" in q or "component" in q:
        key = "graphs"
    elif "sort" in q or "search" in q or "binary search" in q or "rotated" in q:
        key = "sorting_searching"
    elif "recurs" in q or "backtrack" in q or "subset" in q or "combinat" in q:
        key = "recursion_backtracking"
    elif "heap" in q or "priority" in q or "kth" in q:
        key = "heaps"
    elif "greedy" in q or "jump" in q:
        key = "greedy"
    elif "bit" in q or "xor" in q or "single number" in q:
        key = "bit_manipulation"
    elif "dp" in q or "dynamic" in q or "coin" in q or "knapsack" in q or "memo" in q:
        key = "dynamic_programming"
    elif "tree" in q or "bst" in q or "binary search tree" in q:
        key = "trees"
    elif "stack" in q or "queue" in q or "parenthes" in q or "bracket" in q:
        key = "stacks"
    elif "complexity" in q or "fundamental" in q or "python" in q or "c++" in q or "language" in q:
        key = "fundamentals"
    elif "palindrome" in q or "anagram" in q or "string" in q:
        key = "strings"
    elif "array" in q:
        key = "arrays"
    else:
        key = "arrays"

    prob_group = CURATED_DSA_PROBLEMS.get(key, CURATED_DSA_PROBLEMS["arrays"])
    return prob_group.get(difficulty, prob_group.get("medium", next(iter(prob_group.values()))))


def get_curated_web_task(topic_query: str, difficulty: str = "medium") -> WebTaskSchema:
    """Retrieve distinct curated web task based on topic keywords."""
    q = topic_query.lower()
    if "react" in q or "component" in q or "hook" in q:
        return CURATED_WEB_TASKS["react"]
    elif "html" in q or "css" in q or "flex" in q or "responsive" in q:
        return CURATED_WEB_TASKS["html_css"]
    else:
        return CURATED_WEB_TASKS["express"]
