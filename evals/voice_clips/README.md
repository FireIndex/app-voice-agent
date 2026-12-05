# Voice test clips

Audio files in this folder are **not committed**: they are other people's voices. Record only
people who agree to it, and use the clips only for testing.

## Week 1: 5 Hinglish clips through Groq speech-to-text

Put each speaker's clips in their own folder, named `clip01` to `clip05`, for example
`male-adult/clip01.m4a` (wav, mp3, m4a, ogg or webm all work with Groq).
Say each line once, at normal speed, the way you would say it to a person.

Run the test from the repo root: `uv run python evals/check_stt.py`. It sends every clip twice,
without and with a word hint, and prints what Groq heard.

| Clip | Say exactly | Groq must get right |
| --- | --- | --- |
| clip01 | "Delhi mein 4 lakh tak ki CNG hatchback chahiye, 70 hazaar km se kam chali ho." | Delhi, 4 lakh, CNG, hatchback, 70 hazaar |
| clip02 | "4 lakh tak ki CNG hatchback chahiye... चार नहीं, पाँच लाख." | Both budgets, and that 5 lakh is the last one |
| clip03 | "Pehli wali kitne saal purani hai, aur kitne owner rahe?" | Pehli wali, saal, owner |
| clip04 | "Alto 800 aur Wagon R compare karo, Noida aur Gurugram mein bhi dikhao." | Alto 800, Wagon R, Noida, Gurugram |
| clip05 | "Theek hai, Saturday ko dekhne jaana hai." | Saturday |

Groq may write Hindi words in Devanagari or in English letters. Both are fine if the meaning is right.

## Results (5 Dec 2026, whisper-large-v3-turbo, language "hi", with the word hint)

| Clip | Speaker | What Groq returned | Different from the script | Breaks the demo story? |
| --- | --- | --- | --- | --- |
| clip01 | male-adult | दिल्ली में 4,020 CNG hatchback चाहिए, 70,000 km से कम चली हो. | "4 lakh" became "4,020" | **Yes.** The search would get the wrong budget |
| clip02 | male-adult | चार लाख तक कि CNG हेज़बेक चाहिए? नहीं, चार नहीं, पाच लाख. | "hatchback" in Devanagari | No. Both budgets are there, and 5 lakh is the last one |
| clip03 | female-adult | पहली वाली कितने साल पुरानी हैं, कितने ओनर हैं? | "aur" and "rahe" are missing | No. The meaning is the same |
| clip03 | male-adult | पहली वाली कितने साल पुरानी हैं और कितने ओनर रहे हैं? | Nothing | No |
| clip04 | male-adult | Alto 800 और Wagner compare करो, Noda और Gurghau में भी दिखाओ. | "Wagner", "Noda", "Gurghau" | Maybe. The LLM must still pick Wagon R, Noida and Gurgaon |
| clip05 | female-old | ठीक है, Saturday को देखने जाना है. | Nothing | No |
| clip05 | male-adult | ठीक है, Saturday को देखने जाना है. | Nothing | No |

What we learned:

- **Use language "hi".** With "en", Groq made up English ("I love you.") and even wrote
  Gujarati script.
- **Use the word hint** (`WORD_HINT` in `check_stt.py`). Without it, "CNG" became "C&G",
  "Saturday" became "सेटरे" and "70 hazaar" became "सत्र जार". With it, all three came out right.
- **The hint does not fix every word.** "Wagon R", "Noida" and "Gurugram" are in the hint but
  still came out wrong. Without the hint, Noida was right ("नोईडा"), so a hint can also hurt.
- **Lakh amounts are the weak spot.** "4 lakh" became "4,020" (without the hint: "4,0,0,0").
  So the agent must read the budget back before it searches (core check 5).
- **Names will come in wrong spellings.** So the search tool should take the city from a fixed
  list (New Delhi, Noida, Gurgaon, Ghaziabad), and the LLM picks the closest one.
- Hindi words come back in Devanagari, most English words in English letters. Gemini reads both.
- Speed: 0.2 to 0.6 s per clip. When many calls run in a row, some took about 3 s, most likely
  because the free plan limits requests per minute.

Test clip01 again in week 4, through LiveKit.
