# Voice test clips

Audio files in this folder are **not committed**: they are other people's voices. Record only
people who agree to it, and use the clips only for testing.

## 5 Hinglish clips through speech-to-text

Put each speaker's clips in their own folder, named `clip01` to `clip05`, for example
`male-adult/clip01.m4a` (wav, mp3, m4a, ogg or webm all work).
Say each line once, at normal speed, the way you would say it to a person.

Run the test from the repo root: `uv run python -m evals.check_stt`. It sends every clip to
Deepgram and prints what it heard.

`uv run python -m evals.check_stt_stream` sends each clip the way the voice agent does: live,
at speaking speed, with the agent's own settings (`make_stt` in `agent/speech.py`). It also
prints the language Deepgram named and how soon the last words came after the speech ended.
On 12 Dec, with `language_hint` Hindi and English, all 7 clips came out right, every part
named Hindi, and the last words came within about 0.5 s. Live, numbers come as words
("चार लाख"), which the LLM reads fine.

| Clip | Say exactly | Must come out right |
| --- | --- | --- |
| clip01 | "Delhi mein 4 lakh tak ki CNG hatchback chahiye, 70 hazaar km se kam chali ho." | Delhi, 4 lakh, CNG, hatchback, 70 hazaar |
| clip02 | "4 lakh tak ki CNG hatchback chahiye... चार नहीं, पाँच लाख." | Both budgets, and that 5 lakh is the last one |
| clip03 | "Pehli wali kitne saal purani hai, aur kitne owner rahe?" | Pehli wali, saal, owner |
| clip04 | "Alto 800 aur Wagon R compare karo, Noida aur Gurugram mein bhi dikhao." | Alto 800, Wagon R, Noida, Gurugram |
| clip05 | "Theek hai, Saturday ko dekhne jaana hai." | Saturday |

Hindi words may come back in Devanagari or in English letters. Both are fine if the meaning is
right.

## Result: Deepgram, not Groq (6 Dec 2026)

Deepgram got all 7 clips right. Groq Whisper (tested on 5 Dec) broke the demo budget in clip01,
so it was dropped.

| Clip | Speaker | Groq Whisper (with a word hint) | Deepgram (nova-3, "multi", key terms) |
| --- | --- | --- | --- |
| clip01 | male-adult | दिल्ली में **4,020** CNG hatchback चाहिए, 70,000 km से कम चली हो. | दिल्ली में चार लाख तक की CNG hatchback चाहिए. सत्तर हज़ार kilometer से कम चली हो. |
| clip02 | male-adult | चार लाख तक कि CNG हेज़बेक चाहिए? नहीं, चार नहीं, पाच लाख. | चार लाख तक की CNG hatchback चाहिए. नहीं, चार नहीं पांच लाख. |
| clip03 | female-adult | पहली वाली कितने साल पुरानी हैं, कितने ओनर हैं? | पहली वाली कितने साल पुरानी है, कितने owner हैं? |
| clip03 | male-adult | पहली वाली कितने साल पुरानी हैं और कितने ओनर रहे हैं? | पहली वाली कितने साल पुरानी है और कितने owner रहे हैं? |
| clip04 | male-adult | Alto 800 और **Wagner** compare करो, **Noda** और **Gurghau** में भी दिखाओ. | Alto 800 और Wagon R compare करो. Noida और गुड़गांव में भी दिखाओ. |
| clip05 | female-old | ठीक है, Saturday को देखने जाना है. | ठीक है, Saturday को देखने जाना है. |
| clip05 | male-adult | ठीक है, Saturday को देखने जाना है. | ठीक है. Saturday को देखने जाना है. |

What we learned:

- **Use "multi" mode with key terms** (`KEY_TERMS` in `agent/speech.py`). Without "owner" in the
  key terms, "multi" heard "hour". Monolingual "hi" got "owner" right but wrote "CNG" as
  "सी एन जी".
- Deepgram writes amounts the way the speaker said them ("चार लाख"), so the LLM gets the right
  number. Still read the budget back before searching (core check 5).
- City names can come back in other forms: "Gurugram" came back as "गुड़गांव". So the search
  tool takes the city from a fixed list, and the LLM picks the closest one.
- Speed: 1.0 to 1.6 s per clip. This test sends whole files; in the voice app Deepgram streams
  while the user speaks, so measure it again in week 4 and test clip01 there too.
- Price: about $0.006 a minute. The $200 free credit covers about 34,000 minutes.

## Text-to-speech

Run `uv run python evals/check_tts.py`. It speaks the test sentences and saves the audio in
`evals/tts_samples/` (not committed). Listen for car names, amounts and listing IDs.

`TTS_PROVIDERS` in `.env` sets the order: `speechify,gemini` means Speechify speaks, and Gemini
speaks only if Speechify fails. Put one name to test it alone, or change the order.

What we learned (6 Dec 2026):

- **Send Devanagari, not Roman Hinglish.** "Delhi mein 4 lakh" in English letters could not be
  understood with any service we tried (Deepgram, OpenAI, Gemini). Write Hindi words in
  Devanagari and keep car words in English: "इस Wagon R में AC है".
- Deepgram's Hindi voices could be understood but did not sound good: one lisped, one sounded
  like reading a script and shouting.
- Gemini 3.8 Flash-Lite TTS with the voice `hi-in-csagent-10` sounds right. The first audio
  came after 0.6 to 1.1 s. Its price doubles on 1 Jan 2027, so it was first the backup. On
  12 Dec it became the first choice: in the voice tests the user liked it more than Speechify.
  Since 13 Dec it is the backup again: it allows only 100 requests a day, one per sentence.
- Speechify (`simba-3.5`, Hindi voice `ishita`): the user found the voice good, and it has free
  credits, so it was first the first choice. The first audio came after 0.4 to 1.3 s. On
  12 Dec it became the backup: in the voice tests it sounded worse and read our text less well.
  Since 13 Dec it is the first choice again, because of Gemini's daily limit.
