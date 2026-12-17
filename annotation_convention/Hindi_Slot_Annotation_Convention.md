# Hindi Annotation & Slot-Mapping Convention: `<PLACE>`, `<OBJECT>`, `<TIME>`

**Dataset:** `ARTPARK-IISc/Vaani-Atypical-Speech-Corpus`, config `Hindi` (Vaani Euphonia Pilot)  
**Convention version:** 1.2 (2026-12-15)  
**Classes:** `PLACE`, `OBJECT`, `TIME`

This convention is written for two kinds of reader: Hindi annotators, and the engineers who run LLM/NLP tagging pipelines. Both must produce **byte-identical** output for the same row. To make that possible, every rule below is stated as a test on the Hindi text alone. Where a rule needs a word list, the list is in the YAML spec (Appendix A). If this document and the YAML disagree, the YAML wins.

Rule IDs (for example **R2.6b**) are cited in the worked examples and in QA reports.

---

## 1. Dataset Scope & Image-Text Grounding Policy

### R1.1 What the Hindi subset contains

| Field | Content | Role in this convention |
|---|---|---|
| `file_name` | WAV segment id, e.g. `Vaani-Euphonia-Pilot-103014-Image-115-Sample-1.wav` | Row key |
| `audio` | 16 kHz mono WAV | Not used for tagging |
| `speaker_id` | Contributor id | Not used |
| `language` | Always `Hindi` | Not used |
| `prompt_file_type` | `image` / `video` | Not used for tag decisions (R1.5) |
| `prompt_file_name` | e.g. `Vaani-Euphonia-Pilot-Image-115.jpg` | Context only |
| **`transcription`** | "Intended" Devanagari transcription (with code-mixed English), written by a person familiar with the speaker | **The only field that is tagged** |
| `verbatim_transcription` | Word-for-word record by a non-specialist, with markup (`<PAUSE>`, `[unintelligible]`, `{english}`, `<noise>`, `--`) | Reading aid only (R1.2) |
| `difficulty_level` | Low / Medium / High | Not used |
| `duration_s` | Seconds | Not used |
| *(new)* `tagged_transcription` | `transcription` with inline tags | **Primary output** (R1.3) |
| *(new)* `entities` | JSON object derived from the tags | **Secondary output** (R1.3) |

### R1.2 Tagged field

Tag **`transcription`** only.

- **`verbatim_transcription` is a reading aid only.** An annotator may look at it to understand an unclear word in `transcription`. It never adds, removes or changes a tag: it is frequently `[unintelligible]` and often describes a different utterance from `transcription`.
- **No markup in entities.** Verbatim markup (`<noise>`, `<static noise>`, `<PAUSE>`, `[unintelligible]`, curly-brace glosses such as `{dry}`) never appears inside a span or an `entities` value.
- **No guessing.** If a word is unintelligible and absent from `transcription`, do not reconstruct it. Only words present in `transcription` are tagged.

### R1.3 Output record

Each annotated row is one JSON line:

```json
{"file_name": "...", "transcription": "<unchanged raw text>",
 "tagged_transcription": "<raw text + tags>",
 "entities": {"PLACE": ["..."], "OBJECT": ["..."], "TIME": []},
 "row_status": "tagged", "convention_version": "1.2"}
```

- **`tagged_transcription`** is the primary, span-level output. **Every** occurrence of an entity is tagged (except earlier copies in a disfluent repetition, R4.5).
- **`entities`** is derived mechanically from `tagged_transcription`, never annotated separately:
  - It always has all three keys, `PLACE`, `OBJECT` and `TIME`, in that order. A class with no mentions gets an empty list `[]`; the key is never omitted.
  - Each value is the exact span text, including any internal spaces or genitive words.
  - Values are **deduplicated** (exact string match) and listed in order of first occurrence. For example, `दुकान` said twice appears once.
  - Skipped rows (R1.4) get `{"PLACE": [], "OBJECT": [], "TIME": []}`.
- **`row_status`** takes one of three values: `tagged`, `skipped_non_hindi` or `skipped_no_devanagari`. A row that is `tagged` may still legitimately contain zero tags.

### R1.4 Row gate (applied before any tagging)

| Condition (tested on raw `transcription`) | `row_status` | Tags allowed |
|---|---|---|
| Contains no Devanagari letter at all (e.g. a row consisting only of `hshsjsjsjs`) | `skipped_no_devanagari` | none |
| Contains any Marathi function word from `row_skip.non_hindi_markers` (`आहे`, `आहेत`, `आणि`, `मध्ये`, `दिसत`, `आहोत`) | `skipped_non_hindi` | none |
| Otherwise | `tagged` | per this convention |

A single regional spelling inside an otherwise Hindi row (for example `पाणी` for `पानी`) does **not** trigger the skip. That word is tagged under R2.9.

### R1.5 Image Grounding Rule (normative)

**Tags are assigned purely by the Hindi lexical semantics of the `transcription`. The prompt image or video never adds, removes or changes a tag.**

1. **Mentioned but not visible: tag it.** In `<PLACE>बाज़ार</PLACE> जा रहा हूँ` and `<TIME>कल सुबह</TIME>`, both spans are tagged even though no market or time is depicted. The same holds for personal asides such as `मेरे <PLACE>घर</PLACE> के पास भी ऐसी दुकान है`.
2. **Visible but not mentioned: do not tag it.** Nothing is inserted.
3. **Tie-breaker when image and text diverge: the text wins.** Suppose the speaker says `मंदिर` and the image shows a mosque. The output is still `<PLACE>मंदिर</PLACE>`.
   - The annotator *may* set an optional, non-normative QA field `"image_text_mismatch": true`. This field never affects the tags.
4. **Ambiguous words are resolved from sentence context only.** Section 4 gives a textual test for each case, and a default when the test is inconclusive. The image is not consulted. This keeps text-only LLM pipelines and human annotators in agreement.

---

## 2. Placeholder Format & Hindi Span-Boundary Rules

### R2.1 Tag syntax

- Exactly three tags, uppercase, with no attributes: `<PLACE>…</PLACE>`, `<OBJECT>…</OBJECT>`, `<TIME>…</TIME>`.
- **No nesting, no overlap.** A span lies entirely inside or entirely outside every other span.
- A span is never empty, and never begins or ends with whitespace.

### R2.2 Text invariance

**Never edit the transcription.** Removing all tags from `tagged_transcription` must return a string that is byte-identical to `transcription`. That includes:
- stray quotes (`""स्कूल`) and double spaces;
- `l` used as a danda;
- misspellings (`सइकिल`), Latin tokens (`AC`, `atm`) and nukta variants (`ज़`/`ज`).

Do not lemmatize, spell-correct or normalize anything.

### R2.3 Word-boundary rule

Tags are placed only at word boundaries. The character immediately outside a tag must be either the start or end of the string, whitespace, or punctuation: `" ' “ ” । , . ! ? ; : ( ) |`.

Further constraints:
- **Quotes and punctuation always stay outside:** `"<PLACE>किचन</PLACE>"`, not `<PLACE>"किचन"</PLACE>`.
- **Fused tokens are left untagged.** A noun written fused to a copula or other word (for example `मंदिरहै`) is never split. The validator reports it as warning W02 for data cleaning.
- **Hyphens and dots** may appear inside a span only between two letters: `<OBJECT>टी-शर्ट</OBJECT>`, `<PLACE>टी.वी.टावर</PLACE>`.
- **The only exception** to the boundary rule is a stutter fragment; see R4.5.
- **A span never crosses a line break.**

### R2.4 Postpositions (परसर्ग / कारक चिह्न) stay outside

Every standalone postposition stays **outside** the span, so that substituting a slot value keeps the sentence grammatical:

- **Simple postpositions:** `में`, `मे`, `पर`, `पे`, `से`, `को`, `तक`, `ने`
- **Compound postpositions, which stay outside as a whole:** `के पास`, `के अंदर/अन्दर`, `के बाहर`, `के ऊपर`, `के नीचे`, `के सामने`, `के पीछे`, `के बगल में`, `के साथ`, `के लिए`, `के बाद`, `से पहले`, `की तरफ`, `की ओर`, `के बीच`, `के किनारे`, `के दौरान`, `के आसपास`, `के अलावा`, `के कारण`, `की वजह से`
- **Emphatic and other particles:** `भी`, `ही`, `तो`, `तक` (emphatic), `जी`, `वाला/वाली/वाले` when it is not inside a compound (R2.6b)

Examples: `<PLACE>घर</PLACE> में`, `<OBJECT>मेज़</OBJECT> पर`, `<TIME>सुबह</TIME> से`, `<PLACE>बैंक</PLACE> के बाहर`, `<OBJECT>पेड़</OBJECT> भी`.

Genitive markers (`का/की/के`) never sit at the edge of a span. They may appear *inside* a span only under R2.6b and R2.6d.

Pronouns fused with a postposition (`इसमें`, `उसमें`, `जिसमें`) are never tagged.

### R2.5 Oblique and inflected forms (तिर्यक रूप / बहुवचन)

Tag the exact surface form that was transcribed, in whatever number, case or gender it appears: `<PLACE>कमरे</PLACE> में`, `<OBJECT>कपड़ों</OBJECT> को`, `<OBJECT>किताबें</OBJECT>`, `<OBJECT>गाड़ियां</OBJECT>`, `<OBJECT>बसें</OBJECT>`. English plurals are handled the same way: `<OBJECT>लाइट्स</OBJECT>`, `<OBJECT>बुक्स</OBJECT>`.

### R2.6 Compound nouns and genitive phrases (समास व का/की/के निर्माण)

**R2.6a: Bare noun + noun compound.** When two or more nouns are adjacent with no postposition between them and together name one thing, they form **one span**. The class of the span is the class of the **last noun** (the head rule).

| Phrase | Tagged |
|---|---|
| `रेलवे स्टेशन` | `<PLACE>रेलवे स्टेशन</PLACE>` |
| `बस स्टैंड` / `बस स्टॉप` | `<PLACE>बस स्टैंड</PLACE>` (head स्टैंड, so PLACE) |
| `दीवार घड़ी` | `<OBJECT>दीवार घड़ी</OBJECT>` (head घड़ी, so OBJECT) |
| `पुलिस स्टेशन`, `स्कूल बिल्डिंग`, `मेट्रो स्टेशन` | `<PLACE>…</PLACE>` |
| `मोटर साइकिल`, `डाइनिंग टेबल`, `स्ट्राबेरी केक`, `ATM कार्ड` | `<OBJECT>…</OBJECT>` |
| `केनरा बैंक`, `टीवीएस शोरूम` (named establishments) | `<PLACE>…</PLACE>` |

There is one exception. If the first noun is the **subject of the clause**, which you can tell from verb agreement, the nouns are not a compound and each is tagged separately. In `मेट्रो प्लेटफॉर्म पर खड़ी है`, the verb खड़ी agrees with मेट्रो, so the output is `<OBJECT>मेट्रो</OBJECT> <PLACE>प्लेटफॉर्म</PLACE> पर खड़ी है`.

**R2.6b: Content/purpose genitive gives one span.** The phrase `N1 का/की/के/वाला/वाली/वाले N2` is **one span** if and only if both of these hold:
- N2 is a container, a shop or venue, or a machine or tool;
- N1 is what N2 holds, sells, serves or is used for.

Test it with a paraphrase. The genitive is a content/purpose genitive when one of these is natural: "N2 जिसमें/जहाँ N1 रखा जाता/बिकता/मिलता है", or "N2 जो N1 के काम आती है". The span takes the head class.

| Phrase | Tagged |
|---|---|
| `पानी की बोतल` | `<OBJECT>पानी की बोतल</OBJECT>` |
| `चाय की दुकान`, `किताब की दुकान`, `कपड़े की दुकान`, `चाय वाली दुकान` | `<PLACE>…</PLACE>` |
| `तौलने की मशीन`, `खाने का सामान`, `पूजा की सामग्री` | `<OBJECT>…</OBJECT>` |

**R2.6c: Every other genitive is split.** Covered are genitives of material, colour, owner, whole, location and time. Each side is tagged independently if it is taggable.

| Phrase | Tagged | Reason |
|---|---|---|
| `लकड़ी की अलमारी` | `लकड़ी की <OBJECT>अलमारी</OBJECT>` | material |
| `सफेद रंग का खंबा` | `सफेद रंग का <OBJECT>खंबा</OBJECT>` | colour |
| `स्कूल की बिल्डिंग` | `<PLACE>स्कूल</PLACE> की <PLACE>बिल्डिंग</PLACE>` | whole/part |
| `मेट्रो के गेट` | `<OBJECT>मेट्रो</OBJECT> के <OBJECT>गेट</OBJECT>` | whole/part |
| `इन्डिया का फ्लैग` | `<PLACE>इन्डिया</PLACE> का <OBJECT>फ्लैग</OBJECT>` | owner (named place) |
| `एयर एशिया का प्लेन` | `एयर एशिया का <OBJECT>प्लेन</OBJECT>` | owner (organization, untagged) |
| **`सुबह की चाय`** | **`<TIME>सुबह</TIME> की <OBJECT>चाय</OBJECT>`** | time modifier, so two spans |

**R2.6d: Time compound.** A TIME expression, followed by `का/की/के`, followed by a time-unit head (`समय`, `टाइम`, `वक्त`, `मौसम`, `दिन`, `रात`, `सुबह`, `शाम`, `दोपहर`, `महीना/महीने`, `साल`, `हफ्ता/हफ्ते`, `छुट्टियाँ`) forms **one** TIME span. Examples: `<TIME>दोपहर का समय</TIME>`, `<TIME>गर्मी का मौसम</TIME>`, `<TIME>छुट्टी के दिन</TIME>`, `<TIME>खाने का टाइम</TIME>`.

**R2.6e: Lexicalized "किनारे" places.** `नदी किनारे`, `सड़क किनारे`, `समुद्र किनारे`, `तालाब किनारे` and `नहर किनारे` (written without `के`) each form one span: `<PLACE>नदी किनारे</PLACE>`. With `के`, the compound postposition rule (R2.4) applies instead: `<PLACE>नदी</PLACE> के किनारे`.

**R2.6f: Coordination is never inside a span.** `<OBJECT>सोफा</OBJECT> और <OBJECT>टेबल</OBJECT>`, `<OBJECT>बाइक</OBJECT> और <OBJECT>कार</OBJECT>`. When the head of the first conjunct is elided, tag only the complete conjunct: `पुलिस और <PLACE>फायर स्टेशन</PLACE>`.

### R2.7 Adjectives, determiners and numbers

**For `<PLACE>` and `<OBJECT>`, use the minimal head.** The following stay **outside** the span:
- **Determiners and quantifiers:** `एक, दो, यह, वह, ये, वो, इस, उस, कुछ, बहुत, सारे/सारी, सब, सभी, हर, कई, कोई, थोड़ा, पूरा`
- **Possessives:** `मेरा, हमारे, अपने, उसका`, and so on
- **Numerals:** digits and number words
- **Descriptive adjectives:** colour (`लाल`, `रेड`), size (`बड़ा`, `छोटा`), quality (`सुंदर`, `साफ`, `नया`, `ठंडा`) and material genitive (`लकड़ी की`)

Examples: `एक बड़ी <PLACE>दुकान</PLACE>`, `बहुत सारी <OBJECT>किताबें</OBJECT>`, `ठंडा <OBJECT>पानी</OBJECT>`, `ब्लू कलर <OBJECT>जार</OBJECT>`.

*Exceptions, which are tagged whole:*
- proper names that contain an adjective: `<PLACE>लाल किला</PLACE>`;
- lexicalized English loan compounds: `ड्राई फ्रूट्स`, `कोल्ड ड्रिंक`, `डाइनिंग टेबल`, `स्विमिंग पूल`, `ब्लैक बोर्ड`;
- numbers that are part of a name: `<PLACE>सेक्टर 5</PLACE>`.

**For `<TIME>`, the value stays inside.**
- **Inside:** numerals, demonstratives and temporal adjectives. Examples: `<TIME>पाँच बजे</TIME>`, `<TIME>दो घंटे</TIME>`, `<TIME>इस साल</TIME>`, `<TIME>पिछले हफ्ते</TIME>`.
- **Outside:** distributive and quantity words: `हर, प्रत्येक, कुछ, कई, बहुत, सारे, सभी, पूरे`. Examples: `हर <TIME>सुबह</TIME>`, `पूरे <TIME>दिन</TIME>`.
- **Contiguous time words** merge into one span: `<TIME>कल सुबह आठ बजे</TIME>`, `<TIME>रोज़ सुबह</TIME>`.
- **Ranges** are split at the postposition: `<TIME>पाँच</TIME> से <TIME>सात बजे</TIME> तक`.
- **Verbal clock forms:** tag the numeral only, as in `<TIME>12</TIME> बज रहे है`, because `बज रहे` is the verb.

### R2.8 Loanwords (आगत शब्द)

English words spoken in Hindi follow exactly the same rules as native words, whether they are written in Devanagari (`हॉस्पिटल`, `स्कूल`, `टेबल`, `मोबाइल`, `पार्क`, `किचन`, `टाइम`) or left in Latin script (`AC`, `atm`). Treat `अस्पताल` and `हॉस्पिटल` identically. Do the same for `मेज़` and `टेबल`, and for `बाज़ार` and `मार्केट`.

### R2.9 Non-standard spellings

Tag the surface form of a misspelled or regional variant as follows:
- If **every plausible reading has the same class**, tag it with that class. Examples: `सइकिल`, `बीके` (bike), `पेड` (पेड़), `फ्रीज` (fridge), `पंख` (पंखा or feather), `पाणी`.
- If the readings would fall into different classes, or the intended word cannot be identified from the text, leave the token **untagged**.

---

## 3. Operational Definitions (Hindi Inclusion & Exclusion Criteria)

### R3.1 `<PLACE>`: स्थान / जगह / परिवेश

**Definition.** A location that a person can be in, at, or go to.

**Include:**
- **Indoor spaces:** `कमरा, रसोई/किचन, आँगन, बालकनी, हॉल, क्लासरूम, ऑफिस`
- **Shops and venues:** `दुकान, मार्केट/बाज़ार, मॉल, शोरूम, होटल, बेकरी, जिम, थिएटर`
- **Buildings and institutions:** `घर, बिल्डिंग, मंदिर, मस्जिद, चर्च, अस्पताल/हॉस्पिटल, स्कूल, कॉलेज, बैंक, म्यूजियम`
- **Infrastructure:** `सड़क/रोड, रास्ता, गली, पुल/ब्रिज, स्टेशन, प्लेटफॉर्म, बस स्टैंड, एयरपोर्ट, टावर`
- **Outdoor settings, water bodies and landforms:** `पार्क, गार्डन, मैदान, खेत, नदी, नहर, तालाब, समुद्र, बीच (beach), पहाड़, जंगल, नदी किनारे`
- **Settlements and named locations:** `गाँव, शहर, दिल्ली, असम, इंडिया`
- **The generic noun** `जगह`
- **A fixed structural part used as a location**, i.e. directly followed by a locative postposition: `<PLACE>छत</PLACE> पर`, `<PLACE>दीवार</PLACE> पर`, `<PLACE>फर्श</PLACE> पर`, `<PLACE>सीढ़ियों</PLACE> पर`, `<PLACE>दरवाज़े</PLACE> के पास` (R4.4)
- **An event noun in a locative + motion/presence frame** (R4.3)

Named geographic locations are always `<PLACE>`, including when they appear as a possessor.

**Exclude:**
- **Spatial and directional adverbs:** `बाएँ, दाएँ, यहाँ, वहाँ, इधर, उधर, ऊपर, नीचे, अंदर, बाहर, पास, दूर, सामने, पीछे, आगे, साइड`, and bare `किनारे`
- **Vehicles,** which are OBJECT (R4.1)
- **Structural parts not used as a location,** which are OBJECT (R4.4)
- **Organizations and brands** that are not used as a venue (`एयर एशिया`)
- **The prompt image itself** (R3.5)

| ✅ Positive | ❌ Negative |
|---|---|
| `यह एक <PLACE>बस स्टॉप</PLACE> है` | `वहाँ बहुत सारे लोग हैं` (`वहाँ` is an adverb) |
| `<PLACE>बैंक</PLACE> के पास <OBJECT>पेड़</OBJECT> भी है` | `ऊपर लाइट लगी है` (`ऊपर` untagged) |
| `<TIME>शाम</TIME> को <PLACE>मंदिर</PLACE> जाते है` | `लोग <OBJECT>बस</OBJECT> में चल रहे हैं` (not PLACE) |

### R3.2 `<OBJECT>`: वस्तु / चीज़

**Definition.** A tangible, inanimate physical thing.

**Include:**
- **Furniture and household items:** `कुर्सी/चेयर, मेज़/टेबल, सोफा, अलमारी, पलंग, पर्दा`
- **Portable items:** `किताब, कप, गिलास, बोतल, थैला/बैग, चश्मा, बर्तन, प्लेट, माला, पतंग, गुब्बारे`
- **Devices:** `मोबाइल/फोन, टीवी, पंखा/फैन, लाइट, AC, मशीन, घड़ी, कैलेंडर, घंटी`
- **Vehicles:** `कार, गाड़ी, बस, ट्रेन, मेट्रो, बाइक, साइकिल, स्कूटी, ऑटो, रिक्शा, नाव, ठेला`
- **Structural parts when the part itself is described or acted on:** `पीले रंग की <OBJECT>छत</OBJECT> है`, `<OBJECT>दरवाज़ा</OBJECT> खुला है`, `<OBJECT>दीवार</OBJECT> को पेंट कर रहे हैं`. Used as a location, they are PLACE (R4.4).
- **Plants:** `पेड़, पौधे, फूल, घास, पत्ते`
- **Food and drink:** `सेब, रोटी, चाय, पानी, केक, बिस्किट, सब्जी, जूस, पानी की बोतल`
- **Substances:** `पानी, मिट्टी, पत्थर`
- **Clothing:** `कपड़े, साड़ी, कुर्ता`
- **Money:** `पैसे`
- **Representations:** `मूर्ति, पुतला, पोस्टर, झंडा`
- **Generic concrete nouns:** `सामान, चीज़ें`

**Animate entities policy (normative): ALL animate beings are left untagged.** This applies in every grammatical role, and even when the being is for sale or is food. It covers:
- **People, roles, kinship terms and personal names:** `लड़का, औरत, आदमी, लोग, बच्चे, अंकल, आंटी, डॉक्टर, दुकानदार, टीचर, पंडित, अदनान`
- **Deities:** `भगवान, माता, भोले बाबा`
- **Animals, birds and fish:** `कुत्ता, गाय, बिल्ली, घोड़ा, चिड़िया, कबूतर, मछली`

An inanimate *depiction* of a being is an OBJECT: `<OBJECT>मूर्ति</OBJECT>`, `<OBJECT>पुतला</OBJECT>`, `<OBJECT>पोस्टर</OBJECT>`.

**Exclude:**
- **Abstract nouns:** `खुशी, काम, आवाज़, मदद, बात, पूजा, सजावट, सफाई, शांति, नाम`
- **Body parts:** `हाथ, पैर, सिर, आँख, बाल`
- **Pronouns:** `यह, वह, ये, कुछ, सब`
- **Colour nouns:** `रंग, कलर`, so `रेड कलर` is untagged
- **Sky, weather and celestial terms:** `आसमान, बादल, सूरज, चाँद, धूप, हवा, बारिश, अंधेरा`
- **References to the prompt image** (R3.5)

| ✅ Positive | ❌ Negative |
|---|---|
| `"और <PLACE>दीवार</PLACE> पर <OBJECT>फोटो</OBJECT> लगी है"` | `एक लड़का बैठा है` (animate) |
| `<OBJECT>तौलने की मशीन</OBJECT> लगी है` | `सफेद रंग के फूल` (only `फूल` is tagged; `रंग` is not) |
| `ठंडा <OBJECT>पानी</OBJECT> है` | `आसमान नीला है` (sky) |

### R3.3 `<TIME>`: समय / अवधि

**Definition.** An expression that names a point, period or duration in time.

**Include:**
- **Clock times:** `पाँच बजे, सुबह आठ बजे, 12` (in `12 बज रहे हैं`)
- **Parts of the day:** `सुबह, सवेरे, दोपहर, शाम, रात, आधी रात, दिन` (as in `दिन में`)
- **Sunrise and sunset:** `सनसेट, सूर्यास्त, सूर्योदय`
- **Days, months and dates:** `सोमवार, संडे, जनवरी, 2 जनवरी`
- **Seasons, in their temporal sense only:** `बरसात, गर्मियों में, सर्दी के मौसम में`
- **Relative time words:** `आज, कल, परसों, अभी, आजकल, रोज़, रोज़ाना`
- **Durations:** `दो घंटे, दस मिनट, तीन साल`
- **Time compounds** (R2.6d)
- **Meal and event nouns in a temporal frame** (R4.3)

**Exclude:**
- **Action verbs:** `खा रहा है, चल रहा है`
- **Frequency and sequence adverbs:** `अक्सर, कभी, कभी-कभी, हमेशा, बार-बार, फिर, अब, बाद में, पहले`
- **Generic time nouns standing alone:** `समय`, `टाइम`, `वक्त`. These are tagged only inside a time compound (R2.6d).
- **Weather words:** `मौसम` alone, `बारिश`, and `गर्मी/सर्दी` when they mean heat or cold
- **Timepieces:** `घड़ी` and `कैलेंडर` are OBJECT
- **Anything inside a transcriber note**, such as `(21 सेकंड …)`

**Seasonal homographs.** `गर्मी` and `सर्दी` are TIME **only** when they are followed by `में`, `के दिनों`, `का/के मौसम`, or `की छुट्टियाँ`, or when they appear in the plural oblique form (`गर्मियों`). In every other case they are untagged: `गर्मी बहुत थी` is untagged.

| ✅ Positive | ❌ Negative |
|---|---|
| `<TIME>कल सुबह आठ बजे</TIME> हम…` | `हम अक्सर वहाँ जाते हैं` (frequency) |
| `"<TIME>दोपहर का समय</TIME> हो रहा है।"` | `उसका टाइम खराब है` (`टाइम` alone, abstract) |
| `हर <TIME>सुबह</TIME> उठकर…` | `दीवार पर <OBJECT>घड़ी</OBJECT> है` (timepiece) |

### R3.4 Signs and written text

When a speaker reads a sign that names a product, place or time, the named thing is tagged by its own class, exactly as if it had been mentioned in speech (consistent with R1.5): `जहां <OBJECT>ड्राई फ्रूट्स</OBJECT> लिखा है`. The words `लिखा/लिखी/लिखे` and the sign itself (`बोर्ड` is still OBJECT if mentioned) follow their normal rules.

### R3.5 Always untagged (cross-class)

- **References to the prompt itself.** This covers `फोटो/चित्र/पिक्चर/तस्वीर/इमेज/वीडियो` in frames such as `इस फोटो में`, `यह फोटो … का है` and `पिक्चर में`.
  - **Exception:** when the sentence physically places a photo inside the scene, it is an OBJECT: `<PLACE>दीवार</PLACE> पर <OBJECT>फोटो</OBJECT> लगी है`. The validator flags this case as W03 so it can be confirmed.
- **Light-verb (conjunct verb) nouns:** `पूजा करना`, `काम करना`, `बात करना`, `नाश्ता करना`, `मदद करना`.
- **Transcriber meta-notes.** See R4.5.

---

## 4. Hindi Disambiguation & Edge-Case Tie-Breaker Table

| # | Case | Rule (textual test → class) | Examples |
|---|---|---|---|
| **R4.1** | **Vehicles** (`बस, ट्रेन, कार, नाव, ऑटो, मेट्रो, जहाज`) | A movable vehicle is **always `<OBJECT>`**. This holds even after `में/पर`, and even when people are inside it. Fixed venues for vehicles are `<PLACE>` by the head rule. | `लोग <OBJECT>बस</OBJECT> में चल रहे हैं`; `<PLACE>बस स्टैंड</PLACE>`; `<PLACE>मेट्रो स्टेशन</PLACE>`; `<OBJECT>ट्रेन</OBJECT> में बैठकर` |
| R4.1a | **`बस`: vehicle or particle ("only/just")** | `बस` is the noun when it is preceded by a determiner, numeral or adjective, OR followed by a postposition, OR is part of a compound, OR is the subject of a **feminine** verb form (`बस छूट गई`, `बस खड़ी है`). If none of these holds, it is the particle and is **untagged**. | `तो बस रुक गया` (masculine verb, so particle, untagged); `पर आज <OBJECT>बस</OBJECT> छूट गई` |
| **R4.2** | **Timepieces vs time** | `घड़ी, दीवार घड़ी, कैलेंडर, अलार्म` → `<OBJECT>`. The time they show → `<TIME>`. | `एक <OBJECT>घड़ी</OBJECT> है`; `घड़ी में <TIME>पाँच बजे</TIME> हैं` |
| **R4.3** | **Meals** (`नाश्ता, खाना, लंच, डिनर, ब्रेकफास्ट`) | Apply these tests in order: (1) the noun is followed by a form of `करना` → untagged, because it names the activity; (2) it is followed by a temporal frame (`के बाद, से पहले, के पहले, के समय/टाइम/वक्त, के दौरान, तक`) or sits inside a time compound → `<TIME>`; (3) otherwise, food that is seen, cooked, served or kept → `<OBJECT>`. `खाना/खाने` used as a **verb** (`खाने के लिए`, `खाना खाने`, the second word) is untagged. | `"नाश्ता" कर रहा है` (untagged); `<TIME>नाश्ते</TIME> के बाद`; `<TIME>खाने का टाइम</TIME>`; `<OBJECT>खाना</OBJECT> रखा है` |
| R4.3b | **Events** (`शादी, मेला, त्योहार, दिवाली, होली, ईद`) | Apply in order: (1) followed by a temporal frame (as above, plus `पर` in the sense "on [festival]") → `<TIME>`; (2) followed by `में/पर` together with a motion or presence verb (`जाना, आना, घूमना, लगना, खड़े/बैठे होना`) → `<PLACE>`; (3) otherwise untagged. | `<TIME>दिवाली</TIME> पर`; `<TIME>छुट्टी के दिन</TIME>`; `<PLACE>मेले</PLACE> में घूम रहे हैं`; `शादी हो रही है` (untagged) |
| **R4.4** | **Structural parts: classified by usage** | Applies to fixed parts of a building or site (`structural_parts` in Appendix A): `छत, दीवार, फर्श, ज़मीन, सीढ़ियाँ, दरवाज़ा, खिड़की, गेट, खंबा, जाली, छज्जा, चबूतरा`. **(1) Used as a location → `<PLACE>`.** The word is directly followed by a locative postposition (`पर, पे, में, मे, से, तक`, or `के ऊपर/नीचे/पास/सामने/पीछे/अंदर/बाहर/बगल/किनारे/आसपास/बीच`, `की तरफ/ओर`). **(2) Otherwise → `<OBJECT>`.** The part itself is described, located or acted on: it is followed by `है`, a verb, `को`, or a genitive. Enclosed or walkable spaces (`कमरा, घर, आँगन, बालकनी, हॉल, प्लेटफॉर्म`) are always `<PLACE>`. Movable things (furniture, vehicles, items) **never** become PLACE, even after `पर/में`. | `<PLACE>छत</PLACE> पर <OBJECT>गुब्बारे</OBJECT> लगे हैं`; `<PLACE>दीवार</PLACE> पर <OBJECT>फोटो</OBJECT>`; `पीले रंग की <OBJECT>छत</OBJECT> है`; `<OBJECT>दरवाज़ा</OBJECT> खुला है`; but `<OBJECT>मेज़</OBJECT> पर <OBJECT>किताब</OBJECT>` |
| **R4.5** | **Atypical-speech artefacts** | **Stutter fragment** (`क-कमरे`): only the complete word is tagged; the fragment and hyphen stay outside. **Immediate repetition** (identical words separated only by whitespace, as in `बाज़ार बाज़ार`): only the **last** copy is tagged. Repetitions separated by punctuation, `है`, or other words are separate mentions, and each is tagged. **Fillers** (`अं, अ, उह, उम, हम्म, मतलब`, and `वो` as a filler): never tagged, never inside a span. If a filler interrupts a compound, tag only the contiguous segment that contains the head: `रेलवे अं <PLACE>स्टेशन</PLACE>`. **Cut-off or partial words** (ending in `-`, `—` or `…` with no completion): untagged. **Meaningful reduplication** (`सुन्दर सुन्दर`, `छोटी-छोटी`, `अलग-अलग`) is not a disfluency, and is untagged because it is adjectival. | `अं वो क-<PLACE>कमरे</PLACE> में मतलब मेज़ <OBJECT>मेज़</OBJECT> पर` |
| R4.5b | **Transcriber meta-notes** | Comments about the manner of speech are not utterance content, and nothing inside them is tagged. Examples: `रुक रुक कर (अदनान) बोलता है`, `(21 सेकंड मै रुक रुक के कहा)`, `स्पीकर ने विराम लिया फिर से चालू किया`, and any parenthesized remark. 55 Hindi rows contain such notes. | `… <OBJECT>फोन</OBJECT>  है … रुक रुक कर बोलता है` |
| R4.5c | **Quote debris and fused tokens** | Isolated quoted function words (`"और"`) are untagged. Fused tokens (`मंदिरहै`) are untagged (R2.3). Rows that are entirely garbage or non-Hindi are skipped by R1.4. A word that the transcriber could not make out and left out of `transcription` is never reconstructed (R1.2). | `"और"  "लकड़ी की <OBJECT>अलमारी</OBJECT> है"` |
| R4.6 | **Other homographs** | `आम`: a noun (mango, OBJECT) when it is a list item or followed by a postposition or copula; otherwise the adjective "common", untagged. `लाइट`: a noun (OBJECT) unless it precedes a colour word (`लाइट ग्रीन`, which is untagged). `बीच`: PLACE (beach) when followed by `पर/में` or used as a list item; it is the postposition in `के बीच`. `सोना`: gold (OBJECT) or to sleep (untagged), decided by whether it is a noun. `सन`: sun (untagged), but year in `सन 2020` (TIME). | `<OBJECT>आम</OBJECT> है`; `<PLACE>बीच</PLACE> पर लोग खेल रहे है` |

---

## 5. Deterministic Annotator Decision Tree

Apply these steps **in order** to every row. The first step that fires decides the outcome.

```
STEP 0  Row gate (R1.4)
        no Devanagari letter?            → row_status = skipped_no_devanagari, STOP
        contains a Marathi marker word?  → row_status = skipped_non_hindi,     STOP
        otherwise                        → row_status = tagged, continue

STEP 1  Mark regions that are never tagged
        transcriber meta-notes (R4.5b); punctuation and quotes; fused tokens (R2.3)

STEP 2  For each word, discard it as a candidate if it is
        a filler | stutter fragment | earlier copy of an immediate repetition (R4.5)
        a postposition, particle, conjunction, copula or verb (R2.4)
        a pronoun | spatial adverb | frequency adverb (R3.1, R3.3)
        animate (person, role, name, deity, animal) | body part | abstract noun
          | colour noun | sky/weather word (R3.2)
        reference to the prompt | light-verb noun (R3.5)

STEP 3  Build each candidate span around a head noun
        a. extend over compounds: bare N+N (R2.6a), content genitive (R2.6b),
           time compound (R2.6d), lexicalized किनारे (R2.6e)
        b. split at other genitives (R2.6c) and at coordination (R2.6f)
        c. PLACE/OBJECT: trim determiners, numerals, possessives and adjectives (R2.7)
           TIME: keep numerals and demonstratives, trim हर/कुछ/कई/पूरे (R2.7)
        d. keep postpositions and quotes outside (R2.3, R2.4)
        e. use the exact surface form, never modified (R2.2, R2.5)

STEP 4  CHECK <TIME>  (Is the head a point, period or duration in time?)
        clock time, part of day, day, month, date, temporal-sense season,
        relative day, duration, time compound, meal/event in a temporal frame (R4.3)
        NOT a timepiece, frequency adverb, generic समय/टाइम alone, or weather
        yes → <TIME>, next span

STEP 5  CHECK <PLACE>  (Can a person be in, at, or go to it?)
        room, building, shop, institution, road, platform, bridge, park, field,
        water body, landform, settlement, named location, जगह, event in a
        locative + motion frame (R4.3b)
        a fixed structural part directly followed by a locative postposition (R4.4)
        NOT a vehicle (R4.1), movable item, or spatial adverb
        yes → <PLACE>, next span

STEP 6  CHECK <OBJECT>  (Is it a tangible, inanimate physical thing?)
        item, furniture, device, vehicle, structural part (not used as a location), plant, food, drink,
        substance, clothing, money, depiction, सामान/चीज़
        yes → <OBJECT>, next span

STEP 7  LEAVE UNTAGGED

STEP 8  Validate against Section 7 (Appendix A checks). Any E-code is a hard
        failure; fix and re-check. Review W-codes by hand.

STEP 9  Derive `entities` from the tags (R1.3): all three keys, exact span
        text, deduplicated in first-occurrence order, [] for empty classes.
```

**Ambiguity defaults** apply when a Section 4 test is inconclusive:
- `बस` → particle (untagged)
- `गर्मी/सर्दी` → untagged
- a bare brand name with no place cue → `<OBJECT>`
- an event noun with no frame → untagged
- an unidentifiable misspelling → untagged

---

## 6. Worked Hindi Examples

Examples 1–11 are real Hindi rows from the corpus, with the raw text reproduced byte-for-byte. Examples 12–15 are constructed to cover cases the corpus lacks. **Image Context** describes the scene as the transcript indicates; per R1.5, no tag depends on the image. Every example passes all Section 7 checks with zero errors.

#### Example 1: Simple scene · content-genitive compound · quotes · signage

- **Source:** `103014-Image-115-Sample-1.wav`
- **Image Context:** Large dry-fruit shop with balloons on the ceiling, a wooden cupboard and a weighing scale.
- **Raw Hindi Utterance:**
  ```text
  एक बड़ी दुकान है जहां ड्राई फ्रूट्स लिखा है "छत पर गुब्बारे लगे हैं" "और"  "लकड़ी की अलमारी है" "बहुत बड़ा दुकान है" "और तौलने की मशीन लगी है"
  ```
- **Tagged Output:**
  ```text
  एक बड़ी <PLACE>दुकान</PLACE> है जहां <OBJECT>ड्राई फ्रूट्स</OBJECT> लिखा है "<PLACE>छत</PLACE> पर <OBJECT>गुब्बारे</OBJECT> लगे हैं" "और"  "लकड़ी की <OBJECT>अलमारी</OBJECT> है" "बहुत बड़ा <PLACE>दुकान</PLACE> है" "और <OBJECT>तौलने की मशीन</OBJECT> लगी है"
  ```
- **Entities column:**
  ```json
  {"PLACE": ["दुकान", "छत"], "OBJECT": ["ड्राई फ्रूट्स", "गुब्बारे", "अलमारी", "तौलने की मशीन"], "TIME": []}
  ```
- **Rule Applied:** R3.4 the product named on the sign (`ड्राई फ्रूट्स`) is tagged OBJECT; R2.6b `तौलने की मशीन` is one OBJECT span; R2.6c/R2.7 `लकड़ी की` and `बड़ी` stay outside; R4.4 `छत पर` is the location of the balloons, so `छत` is PLACE; R2.3 quotes stay outside; R1.3 the repeated `दुकान` appears once in `entities`.

#### Example 2: PLACE compound · postposition

- **Source:** `103014-Image-128-Sample-2.wav`
- **Image Context:** Roadside bookshop with books on display.
- **Raw Hindi Utterance:**
  ```text
  यह एक किताब की दुकान है सड़क पर जहां पर बहुत सारी किताबें रखी है यहां लोग किताबें खरीदते हैं पैसे देकर
  ```
- **Tagged Output:**
  ```text
  यह एक <PLACE>किताब की दुकान</PLACE> है <PLACE>सड़क</PLACE> पर जहां पर बहुत सारी <OBJECT>किताबें</OBJECT> रखी है यहां लोग <OBJECT>किताबें</OBJECT> खरीदते हैं <OBJECT>पैसे</OBJECT> देकर
  ```
- **Entities column:**
  ```json
  {"PLACE": ["किताब की दुकान", "सड़क"], "OBJECT": ["किताबें", "पैसे"], "TIME": []}
  ```
- **Rule Applied:** R2.6b `किताब की दुकान` is one PLACE span (head दुकान); R2.4 `पर` stays outside; R2.5 plural `किताबें` is the surface form; R2.7 `बहुत सारी` stays outside; R3.2 money is OBJECT.

#### Example 3: TIME + PLACE + OBJECT · colour genitive

- **Source:** `103014-Image-136-Sample-4.wav`
- **Image Context:** Red temple lit up at night with a tree beside it.
- **Raw Hindi Utterance:**
  ```text
  लाल रंग का मंदिर है मंदिर के ऊपर लाइट लगी है रात हो रही है और एक पेड़ है वह है
  ```
- **Tagged Output:**
  ```text
  लाल रंग का <PLACE>मंदिर</PLACE> है <PLACE>मंदिर</PLACE> के ऊपर <OBJECT>लाइट</OBJECT> लगी है <TIME>रात</TIME> हो रही है और एक <OBJECT>पेड़</OBJECT> है वह है
  ```
- **Entities column:**
  ```json
  {"PLACE": ["मंदिर"], "OBJECT": ["लाइट", "पेड़"], "TIME": ["रात"]}
  ```
- **Rule Applied:** R2.6c colour genitive `लाल रंग का` stays outside; R2.4 compound postposition `के ऊपर` stays outside; R3.3 `रात` is TIME; R2.7 `एक` stays outside.

#### Example 4: Time compound · verbal clock · subject vs compound

- **Source:** `103941-Image-774-Sample-306.wav`
- **Image Context:** Metro train at an elevated platform around midday.
- **Raw Hindi Utterance:**
  ```text
  मेट्रो प्लेटफॉर्म पर खड़ी है। "प्लेटफॉर्म पर लोग भी खड़े है।" "दोपहर का समय हो रहा है।" "12 बज रहे है।" "मेट्रो के गेट खुले है।" "जा जा।"
  ```
- **Tagged Output:**
  ```text
  <OBJECT>मेट्रो</OBJECT> <PLACE>प्लेटफॉर्म</PLACE> पर खड़ी है। "<PLACE>प्लेटफॉर्म</PLACE> पर लोग भी खड़े है।" "<TIME>दोपहर का समय</TIME> हो रहा है।" "<TIME>12</TIME> बज रहे है।" "<OBJECT>मेट्रो</OBJECT> के <OBJECT>गेट</OBJECT> खुले है।" "जा जा।"
  ```
- **Entities column:**
  ```json
  {"PLACE": ["प्लेटफॉर्म"], "OBJECT": ["मेट्रो", "गेट"], "TIME": ["दोपहर का समय", "12"]}
  ```
- **Rule Applied:** R2.6a exception: खड़ी agrees with मेट्रो, so two spans; R2.6d `दोपहर का समय` is one TIME span; R2.7 verbal clock: only `12` is tagged; R2.6c part-whole `मेट्रो के गेट` is split; R4.1 metro is OBJECT.

#### Example 5: Loanwords · meal as activity · animate

- **Source:** `110568-Image-967-Sample-694.wav`
- **Image Context:** Kitchen with a dining table, a boy eating breakfast and a fridge.
- **Raw Hindi Utterance:**
  ```text
  ये एक "किचन" है। ये "डाइनिंग टेबल" है। एक "लडका" "नाश्ता" कर रहा है और उसके पीछे "फ्रीज" है।
  ```
- **Tagged Output:**
  ```text
  ये एक "<PLACE>किचन</PLACE>" है। ये "<OBJECT>डाइनिंग टेबल</OBJECT>" है। एक "लडका" "नाश्ता" कर रहा है और उसके पीछे "<OBJECT>फ्रीज</OBJECT>" है।
  ```
- **Entities column:**
  ```json
  {"PLACE": ["किचन"], "OBJECT": ["डाइनिंग टेबल", "फ्रीज"], "TIME": []}
  ```
- **Rule Applied:** R2.8 loanwords `किचन`, `डाइनिंग टेबल` (R2.6a); R4.3 `नाश्ता कर` is the activity, untagged; R3.2 `लडका` is animate, untagged; R2.9 misspelling `फ्रीज` is tagged.

#### Example 6: Vehicle vs venue

- **Source:** `103014-Image-161-Sample-7.wav`
- **Image Context:** Wide road at a bus stop with parked buses and people.
- **Raw Hindi Utterance:**
  ```text
  बहुत बड़ा रोड है "जहां बसें खड़ी है और लोग बस में चल रहे हैं" "यह एक बस स्टॉप है" "रोड के किनारे लोग खड़े हैं"
  ```
- **Tagged Output:**
  ```text
  बहुत बड़ा <PLACE>रोड</PLACE> है "जहां <OBJECT>बसें</OBJECT> खड़ी है और लोग <OBJECT>बस</OBJECT> में चल रहे हैं" "यह एक <PLACE>बस स्टॉप</PLACE> है" "<PLACE>रोड</PLACE> के किनारे लोग खड़े हैं"
  ```
- **Entities column:**
  ```json
  {"PLACE": ["रोड", "बस स्टॉप"], "OBJECT": ["बसें", "बस"], "TIME": []}
  ```
- **Rule Applied:** R4.1 `बसें`/`बस` stay OBJECT even after `में`; head rule R2.6a makes `बस स्टॉप` a PLACE; R2.4 `के किनारे` stays outside.

#### Example 7: Timepiece · reduplicated adjective · structural part

- **Source:** `103020-Image-137-Sample-50.wav`
- **Image Context:** Clean, flower-decorated temple with lights and a wall clock.
- **Raw Hindi Utterance:**
  ```text
  मंदिर सुन्दर सुन्दर फूलों से सजा है", "बहुत साफ मंदिर है", "चार लाइट लगी है", "एक घड़ी है मंदिर में", "मंदिर पीले रंग की छत है", " दो लोग पूजा कर रहे है"
  ```
- **Tagged Output:**
  ```text
  <PLACE>मंदिर</PLACE> सुन्दर सुन्दर <OBJECT>फूलों</OBJECT> से सजा है", "बहुत साफ <PLACE>मंदिर</PLACE> है", "चार <OBJECT>लाइट</OBJECT> लगी है", "एक <OBJECT>घड़ी</OBJECT> है <PLACE>मंदिर</PLACE> में", "<PLACE>मंदिर</PLACE> पीले रंग की <OBJECT>छत</OBJECT> है", " दो लोग पूजा कर रहे है"
  ```
- **Entities column:**
  ```json
  {"PLACE": ["मंदिर"], "OBJECT": ["फूलों", "लाइट", "घड़ी", "छत"], "TIME": []}
  ```
- **Rule Applied:** R4.2 `घड़ी` is OBJECT; R4.5 `सुन्दर सुन्दर` is meaningful reduplication, untagged; R4.4 `छत है` describes the roof itself, so OBJECT; R2.7 `चार`, `पीले रंग की` stay outside; R3.2 `लोग` is untagged.

#### Example 8: TIME + को · bare locative goal · deities

- **Source:** `104666-Image-264-Sample-437.wav`
- **Image Context:** Temple of Kali Mata and Bhole Baba.
- **Raw Hindi Utterance:**
  ```text
  मंदिर है पूजा करते है माता की काली जी की भोले बाबा की शाम को मंदिर जाते है।
  ```
- **Tagged Output:**
  ```text
  <PLACE>मंदिर</PLACE> है पूजा करते है माता की काली जी की भोले बाबा की <TIME>शाम</TIME> को <PLACE>मंदिर</PLACE> जाते है।
  ```
- **Entities column:**
  ```json
  {"PLACE": ["मंदिर"], "OBJECT": [], "TIME": ["शाम"]}
  ```
- **Rule Applied:** R2.4 `को` stays outside `<TIME>शाम</TIME>`; R3.1 bare goal `मंदिर जाते` is PLACE; R3.2 deities are untagged; R3.5 `पूजा करते` is a light verb, untagged.

#### Example 9: Transcriber meta-note · people

- **Source:** `103639-Image-232-Sample-154.wav`
- **Image Context:** College classroom with students, a teacher, lights and a phone.
- **Raw Hindi Utterance:**
  ```text
  कॉलेज है आदमी है बचे है टीचर है लाइट है फोन  है बचे है गर्ल है टीचर है बचे है रुक रुक कर बोलता है
  ```
- **Tagged Output:**
  ```text
  <PLACE>कॉलेज</PLACE> है आदमी है बचे है टीचर है <OBJECT>लाइट</OBJECT> है <OBJECT>फोन</OBJECT>  है बचे है गर्ल है टीचर है बचे है रुक रुक कर बोलता है
  ```
- **Entities column:**
  ```json
  {"PLACE": ["कॉलेज"], "OBJECT": ["लाइट", "फोन"], "TIME": []}
  ```
- **Rule Applied:** R4.5b `रुक रुक कर बोलता है` is a transcriber note, untagged; R3.2 `आदमी, बचे, टीचर, गर्ल` are animate, untagged; R2.2 the double space is preserved.

#### Example 10: Photo as a physical object

- **Source:** `103014-Image-129-Sample-3.wav`
- **Image Context:** Hotel lobby with chairs, a white pillar and a photo on the wall.
- **Raw Hindi Utterance:**
  ```text
  एक होटल है "कुर्सी रखी है सफेद रंग का खंबा है" "बहुत बड़ा बहुत साफ सफाई है" "और दीवार पर फोटो लगी है"
  ```
- **Tagged Output:**
  ```text
  एक <PLACE>होटल</PLACE> है "<OBJECT>कुर्सी</OBJECT> रखी है सफेद रंग का <OBJECT>खंबा</OBJECT> है" "बहुत बड़ा बहुत साफ सफाई है" "और <PLACE>दीवार</PLACE> पर <OBJECT>फोटो</OBJECT> लगी है"
  ```
- **Entities column:**
  ```json
  {"PLACE": ["होटल", "दीवार"], "OBJECT": ["कुर्सी", "खंबा", "फोटो"], "TIME": []}
  ```
- **Rule Applied:** R3.5 exception: `फोटो` hung on a wall is OBJECT (W03 is expected); R4.4 `दीवार पर` is where the photo hangs, so PLACE, while `खंबा है` is OBJECT; R2.6c `सफेद रंग का` stays outside; R3.2 `साफ सफाई` is abstract, untagged.

#### Example 11: Prompt reference · named place · animal

- **Source:** `103020-Image-116-Sample-44.wav`
- **Image Context:** Canara Bank branch with parked vehicles, steps and a dog.
- **Raw Hindi Utterance:**
  ```text
  यह फोटो केनरा बैंक का है, "बैंक के बाहर बाइक और कार खड़ी है", "बैंक में जाने के लिए सीढ़ियां भी है", "बैंक के पास पेड़ भी है", "फोटो में एक कुत्ता भी बैठा है"
  ```
- **Tagged Output:**
  ```text
  यह फोटो <PLACE>केनरा बैंक</PLACE> का है, "<PLACE>बैंक</PLACE> के बाहर <OBJECT>बाइक</OBJECT> और <OBJECT>कार</OBJECT> खड़ी है", "<PLACE>बैंक</PLACE> में जाने के लिए <OBJECT>सीढ़ियां</OBJECT> भी है", "<PLACE>बैंक</PLACE> के पास <OBJECT>पेड़</OBJECT> भी है", "फोटो में एक कुत्ता भी बैठा है"
  ```
- **Entities column:**
  ```json
  {"PLACE": ["केनरा बैंक", "बैंक"], "OBJECT": ["बाइक", "कार", "सीढ़ियां", "पेड़"], "TIME": []}
  ```
- **Rule Applied:** R3.5 `यह फोटो` and `फोटो में` are prompt references, untagged; R2.6a named establishment `केनरा बैंक`; R2.6f coordination is split; R3.2 `कुत्ता` is untagged.

#### Example 12: Multi-word TIME · duration · seasonal homograph

- **Source:** constructed
- **Image Context:** (Constructed.) A morning railway-station trip.
- **Raw Hindi Utterance:**
  ```text
  कल सुबह आठ बजे हम दो घंटे के लिए रेलवे स्टेशन गए थे, गर्मी बहुत थी।
  ```
- **Tagged Output:**
  ```text
  <TIME>कल सुबह आठ बजे</TIME> हम <TIME>दो घंटे</TIME> के लिए <PLACE>रेलवे स्टेशन</PLACE> गए थे, गर्मी बहुत थी।
  ```
- **Entities column:**
  ```json
  {"PLACE": ["रेलवे स्टेशन"], "OBJECT": [], "TIME": ["कल सुबह आठ बजे", "दो घंटे"]}
  ```
- **Rule Applied:** R2.7 contiguous time words merge into `कल सुबह आठ बजे`; numerals stay inside TIME (`दो घंटे`); R2.4 `के लिए` stays outside; R3.3 `गर्मी` means heat, untagged.

#### Example 13: `सुबह की चाय` split · content genitive · `बस` homograph

- **Source:** constructed
- **Image Context:** (Constructed.) Morning routine before going to the market.
- **Raw Hindi Utterance:**
  ```text
  रोज़ सुबह की चाय पीकर वह पानी की बोतल लेकर बाज़ार जाता है, पर आज बस छूट गई।
  ```
- **Tagged Output:**
  ```text
  <TIME>रोज़ सुबह</TIME> की <OBJECT>चाय</OBJECT> पीकर वह <OBJECT>पानी की बोतल</OBJECT> लेकर <PLACE>बाज़ार</PLACE> जाता है, पर <TIME>आज</TIME> <OBJECT>बस</OBJECT> छूट गई।
  ```
- **Entities column:**
  ```json
  {"PLACE": ["बाज़ार"], "OBJECT": ["चाय", "पानी की बोतल", "बस"], "TIME": ["रोज़ सुबह", "आज"]}
  ```
- **Rule Applied:** R2.6c `सुबह की चाय` is TIME + OBJECT; R2.6b `पानी की बोतल` is one OBJECT span; R3.1 not-visible `बाज़ार` is tagged (R1.5); R4.1a `बस छूट गई` is a feminine verb, so the vehicle.

#### Example 14: Disfluency: fillers, stutter, repetition

- **Source:** constructed
- **Image Context:** (Constructed.) Room with a table and a book.
- **Raw Hindi Utterance:**
  ```text
  अं वो क-कमरे में मतलब मेज़ मेज़ पर किताब रखी है।
  ```
- **Tagged Output:**
  ```text
  अं वो क-<PLACE>कमरे</PLACE> में मतलब मेज़ <OBJECT>मेज़</OBJECT> पर <OBJECT>किताब</OBJECT> रखी है।
  ```
- **Entities column:**
  ```json
  {"PLACE": ["कमरे"], "OBJECT": ["मेज़", "किताब"], "TIME": []}
  ```
- **Rule Applied:** R4.5 fillers `अं, वो, मतलब` untagged; fragment `क-` stays outside; in `मेज़ मेज़` only the last copy is tagged; R2.4 `में`, `पर` stay outside.

#### Example 15: Negative: zero tags

- **Source:** constructed
- **Image Context:** (Constructed.) Crowd of happy people and children jumping.
- **Raw Hindi Utterance:**
  ```text
  सब लोग बहुत खुश हैं और बच्चे ऊपर नीचे कूद रहे हैं, मतलब बहुत मज़ा आ रहा है।
  ```
- **Tagged Output:**
  ```text
  सब लोग बहुत खुश हैं और बच्चे ऊपर नीचे कूद रहे हैं, मतलब बहुत मज़ा आ रहा है।
  ```
- **Entities column:**
  ```json
  {"PLACE": [], "OBJECT": [], "TIME": []}
  ```
- **Rule Applied:** R3.2 animate `लोग, बच्चे` untagged; R3.1 adverbs `ऊपर नीचे` untagged; R4.5 filler `मतलब` untagged; abstract `मज़ा` untagged. The row stays `tagged` with zero spans.

---

## 7. Machine-Readable Validation Rules

Every annotated row, whether produced by a person or a model, must pass all **E** checks before it is accepted. **W** checks are reviewed by hand. The word lists and patterns the checks use are in Appendix A.

| Code | Check | Rule |
|---|---|---|
| E01 | Malformed tag: unknown, unbalanced or mismatched | R2.1 |
| E02 | Nested tag | R2.1 |
| E03 | Text modified: `strip_tags(tagged) != transcription` | R2.2 |
| E04 | Empty span, or whitespace at a span edge | R2.1 |
| E05 | Span splits a word or a fused token; `-` before a span that is not a stutter fragment; stutter inside a span | R2.3, R4.5 |
| E06 | Quote, danda, comma or bracket inside a span; `.` or `-` at a word edge inside a span | R2.3 |
| E07 | Span starts or ends with a postposition or genitive | R2.4 |
| E08 | Postposition, compound postposition, conjunction or copula inside a span | R2.4, R2.6f |
| E09 | Span begins with a determiner or quantifier (all tags), or with a numeral (PLACE/OBJECT) | R2.7 |
| E10 | PLACE/OBJECT span begins with a descriptive adjective | R2.7 |
| E11 | Head is on the never-tag list (animate, body part, abstract, pronoun, adverb, sky/weather, bare `समय`) | R3.x |
| E12 | Head belongs to a fixed class but carries a different tag (for example `<PLACE>ट्रेन</PLACE>`) | R3, R4 |
| E13 | Tag inside a transcriber meta-note | R4.5b |
| E14 | Tag in a skipped row, or `row_status` mismatch | R1.4 |
| E15 | In an immediate repetition, a copy other than the last is tagged | R4.5 |
| E16 | `entities` column differs from the column derived from the tags | R1.3 |
| W01 | A word in a class lexicon left untagged: possible missed tag (homographs exempt) | Section 5 |
| W02 | Fused token left untagged; flag for data cleaning | R2.3 |
| W03 | `फोटो/चित्र/पिक्चर` tagged; confirm it is a physical item in the scene | R3.5 |

## 8. Quality Assurance & Inter-Annotator Agreement

1. **Calibration subset.** Before annotating the full Hindi subset, draw a random 5–10% of rows (minimum 100). At least two annotators label it independently, without seeing each other's tags. An automated pipeline counts as one annotator.
2. **Agreement metrics.**
   - **Entity-level F1 (primary).** A span counts as a match only if its tag, start offset and end offset all agree. Report micro-F1 per class and overall.
   - **Cohen's Kappa (κ) (secondary).** Compute κ on token-level labels (`PLACE`/`OBJECT`/`TIME`/none) between two annotators; use Fleiss' κ for three or more. κ = (p<sub>o</sub> − p<sub>e</sub>) / (1 − p<sub>e</sub>), where p<sub>o</sub> is observed agreement and p<sub>e</sub> is chance agreement. Always pair κ with entity-level F1, because the many untagged tokens inflate κ.
3. **Decision thresholds.**

| κ range | Interpretation | Required action |
|---|---|---|
| < 0.40 | Poor to fair | Stop. Revise the ambiguous rules in this convention and retrain annotators. |
| 0.41 – 0.60 | Moderate | Hold a disagreement review; clarify boundary rules before proceeding. |
| 0.61 – 0.74 | Substantial | Acceptable for a pilot; adjudicate edge cases to push agreement to 0.75 or above. |
| ≥ 0.75 | Strong (target) | Guidelines validated. Proceed to full annotation, or to model pre-labelling with human review. |

4. **Feedback loop.** Every disagreement that traces to an unclear rule becomes a new or clarified rule in this convention, plus a new worked example.

## Appendix A: `hindi_slot_spec.yaml`

```yaml
# Hindi slot-tagging spec: Vaani-Atypical-Speech-Corpus (config: Hindi)
# Normative Appendix A of the Hindi Slot Annotation Convention.
# Lexicons are matched after normalization (NFC, nukta removed, chandrabindu->anusvara,
# Latin lowercased) and light suffix stemming of plural/oblique endings.
version: "1.2"
source_field: transcription          # the ONLY field that is tagged
output_field: tagged_transcription
entities_field: entities          # derived: {PLACE:[],OBJECT:[],TIME:[]}, exact span text, dedup, first-occurrence order
reference_field: verbatim_transcription   # reading aid only; never adds/changes tags; its markup never enters a span
row_status_values: [tagged, skipped_non_hindi, skipped_no_devanagari]

tags: [PLACE, OBJECT, TIME]
tag_regex: '<(PLACE|OBJECT|TIME)>|</(PLACE|OBJECT|TIME)>'
nesting: forbidden
invariant: strip_tags(tagged) == raw          # byte-identical round trip

boundaries:
  # character allowed immediately BEFORE an opening tag / AFTER a closing tag
  # (besides start/end of string). '-' before an opening tag only for a stutter fragment.
  allowed_outer_chars: [' ', "\t", "\n", '"', "'", '“', '”', '‘', '’', '।', ',', '.', '!', '?', ';', ':', '(', ')', '|']
  # characters never allowed inside a span ('.' and '-' allowed only between two letters)
  forbidden_inner_chars: ['"', "'", '“', '”', '‘', '’', '।', ',', '!', '?', ';', ':', '(', ')', '|', "\n"]

postpositions:
  simple: [में, मे, पर, पे, से, को, तक, ने]
  genitive: [का, की, के, वाला, वाली, वाले]   # may appear INSIDE a span (compound rule), never at its edge
  compound: [के पास, के अंदर, के अन्दर, के बाहर, के ऊपर, के नीचे, के सामने, के पीछे,
             के बगल में, के साथ, के लिए, के लिये, के बाद, के पहले, से पहले, की तरफ, की ओर,
             के बीच, के किनारे, के दौरान, के आसपास, के आस-पास, के अलावा, के कारण, की वजह से]

hard_boundary_tokens:   # may never appear anywhere inside a span
  [में, मे, पर, पे, से, को, तक, ने, और, या, तथा, व, एवं, है, हैं, था, थी, थे, हो, रहा, रही, रहे]

span_initial_forbidden:
  determiners_quantifiers: [यह, ये, वह, वो, वे, इस, उस, इन, उन, कुछ, बहुत, सारे, सारी, सारा, सब, सभी,
                            हर, प्रत्येक, कई, कोई, थोड़ा, थोड़े, थोड़ी, पूरा, पूरी, पूरे, अनेक, ऐसा, ऐसी, ऐसे,
                            मेरा, मेरी, मेरे, हमारा, हमारी, हमारे, उसका, उसकी, उसके, इसका, इसकी, इसके,
                            अपना, अपनी, अपने, उनका, उनकी, उनके]
  numerals: [एक, दो, तीन, चार, पाँच, पांच, छह, छः, सात, आठ, नौ, दस, ग्यारह, बारह, बीस, पचास, सौ, हज़ार]
  time_allowed_initial: [यह, ये, वह, वो, इस, उस, इन, उन, एक, दो, तीन, चार, पाँच, पांच, छह, छः, सात, आठ,
                         नौ, दस, ग्यारह, बारह, बीस, पचास, सौ, हज़ार]   # TIME may start with these (and digits)
  descriptive_adjectives: [लाल, नीला, नीली, नीले, पीला, पीली, पीले, पिला, हरा, हरी, हरे, काला, काली, काले,
                           सफेद, भूरा, भूरी, भूरे, गुलाबी, नारंगी, केसरी, बैंगनी, सुनहरा, सुनहरी,
                           रेड, ब्लू, ब्ल्यू, ग्रीन, येलो, व्हाइट, वाइट, ब्लैक, पिंक, ऑरेंज, ब्राउन, पर्पल, ग्रे, सिल्वर,
                           बड़ा, बड़ी, बड़े, छोटा, छोटी, छोटे, लंबा, लंबी, लंबे, ऊंचा, ऊंची, ऊंचे,
                           सुंदर, सुन्दर, खूबसूरत, अच्छा, अच्छी, अच्छे, साफ, गंदा, गंदी, गंदे, पुराना, पुरानी, पुराने,
                           नया, नई, नए, नये, ठंडा, ठंडी, ठंडे, गरम, गर्म, ताजा, ताजी, ताजे, खाली, भारी, हल्का,
                           सूखा, गीला, रंगीन, रंग-बिरंगा, रंग-बिरंगी, रंग-बिरंगे, रंगबिरंगी, अलग, अलग-अलग]
  exceptions: [लाल किला, नीली मस्जिद, ब्लैक बोर्ड, व्हाइट बोर्ड, ग्रीन टी]   # lexicalized names, tagged whole

lexicalized_place_compounds: [नदी किनारे, सड़क किनारे, समुद्र किनारे, तालाब किनारे, नहर किनारे]

time_unit_heads:   # TIME compound rule: <TIME>X का/की/के UNIT</TIME>
  [समय, टाइम, वक्त, मौसम, दिन, रात, सुबह, शाम, दोपहर, महीना, महीने, साल, हफ्ता, हफ्ते, छुट्टियां, छुट्टियाँ]

class_lexicon:     # fixed-class heads; a span whose head is listed here must carry this class
  TIME: [सुबह, सवेरे, सवेरा, दोपहर, शाम, रात, आधी रात, दिन, आज, कल, परसों, अभी, आजकल, रोज, रोजाना, प्रतिदिन,
         बजे, बजकर, घंटा, घंटे, मिनट, सेकंड, हफ्ता, हफ्ते, सप्ताह, महीना, महीने, साल, वर्ष,
         सोमवार, मंगलवार, बुधवार, गुरुवार, बृहस्पतिवार, शुक्रवार, शनिवार, रविवार, संडे, मंडे, सैटरडे,
         जनवरी, फरवरी, मार्च, अप्रैल, मई, जून, जुलाई, अगस्त, सितंबर, अक्टूबर, नवंबर, दिसंबर,
         बरसात, सर्दियों, गर्मियों, सनसेट, सूर्यास्त, सूर्योदय, सनराइज]
  PLACE: [घर, कमरा, रसोई, किचन, आंगन, बालकनी, हॉल, क्लासरूम, ऑफिस, दुकान, शॉप, मार्केट, बाजार, मॉल, शोरूम,
          होटल, रेस्टोरेंट, ढाबा, बैंक, स्कूल, कॉलेज, अस्पताल, हॉस्पिटल, मंदिर, मस्जिद, चर्च, गुरुद्वारा, दरगाह,
          स्टेशन, प्लेटफॉर्म, स्टॉप, स्टैंड, अड्डा, एयरपोर्ट, पार्क, गार्डन, बगीचा, मैदान, ग्राउंड, खेत,
          सड़क, रोड, रास्ता, गली, पुल, ब्रिज, नदी, नहर, तालाब, समुद्र, पहाड़, जंगल, गांव, शहर, जगह,
          बिल्डिंग, इमारत, जिम, थिएटर, म्यूजियम, फैक्ट्री, पूल, टावर, किला, बेकरी, थाना, गोदाम,
          दिल्ली, मुंबई, भारत, इंडिया, इन्डिया]
  OBJECT: [कार, गाड़ी, ट्रेन, मेट्रो, बाइक, साइकिल, स्कूटर, स्कूटी, ऑटो, रिक्शा, नाव, ट्रक, जहाज, प्लेन, ठेला,
           पर्दा,
           कुर्सी, चेयर, मेज, टेबल, सोफा, पलंग, बेड, अलमारी, किताब, बुक, कप, गिलास, ग्लास, बोतल, थैला, बैग,
           चश्मा, बर्तन, प्लेट, मोबाइल, फोन, टीवी, पंखा, फैन, घड़ी, कैलेंडर, घंटी, मशीन, मूर्ति, पोस्टर,
           बोर्ड, झंडा, पतंग, गुब्बारा, गुब्बारे, माला, कपड़ा, कपड़े, साड़ी, कुर्ता, पैसा, पैसे,
           पेड़, पेड, पौधा, पौधे, फूल, घास, पत्ता, पत्ते, सेब, केला, रोटी, चाय, पानी, दूध, केक, बिस्किट,
           सब्जी, फल, जूस, सामान, चीज, मिट्टी, पत्थर, एसी, ac, atm, एटीएम]

structural_parts:  # R4.4: PLACE if directly followed by a locative postposition, else OBJECT
  words: [छत, दीवार, फर्श, जमीन, सीढ़ी, दरवाजा, खिड़की, गेट, खंबा, खंभा, जाली, छज्जा, चबूतरा]
  locative_next: [पर, पे, में, मे, से, तक]
  locative_compound: [के ऊपर, के नीचे, के पास, के सामने, के पीछे, के अंदर, के अन्दर, के बाहर, के बगल,
                      के किनारे, के आसपास, के आस-पास, के बीच, की तरफ, की ओर]

homographs:        # sense decided by context (Sec. 4); exempt from lexicon-based checks
  [बस, आम, लाइट, बीच, गर्मी, सर्दी, खाना, खाने, नाश्ता, लंच, डिनर, शादी, मेला, त्योहार, त्यौहार,
   दिवाली, होली, फोटो, चित्र, पिक्चर, तस्वीर, सोना, सन, चिकन]

never_tag:         # a span whose head is one of these is an error
  pronouns: [मैं, मै, हम, तुम, आप, यह, ये, वह, वो, वे, इसमें, उसमें, जिसमें, जिसमे, इसमे, उसमे, यहाँ, यहां,
             वहाँ, वहां, जहाँ, जहां, कुछ, कोई, सब]
  spatial_adverbs: [इधर, उधर, ऊपर, नीचे, अंदर, अन्दर, बाहर, पास, दूर, सामने, पीछे, आगे, बाएँ, बाएं, दाएँ,
                    दाएं, बीचोंबीच, साइड, किनारे, आसपास, आस-पास]
  fillers: [अं, अ, उह, उम, हम्म, हूँ, एह, मतलब]
  people: [लोग, आदमी, औरत, महिला, पुरुष, लड़का, लड़की, लडका, लडकी, बच्चा, बच्चे, बच्ची, बचे, अंकल, आंटी,
           टीचर, स्टूडेंट, डॉक्टर, दुकानदार, पुजारी, पंडित, पादरी, गर्ल, गर्ल्स, बॉय, व्यक्ति, भीड़,
           स्टाफ, भगवान, माता]
  animals: [कुत्ता, बिल्ली, गाय, भैंस, बकरी, घोड़ा, चिड़िया, पक्षी, बर्ड, मछली, बंदर, हाथी, शेर, मुर्गा,
            मुर्गी, कबूतर, तोता]
  body_parts: [हाथ, पैर, सिर, मुंह, आंख, बाल, कान, नाक, चेहरा, कमर, उंगली]
  abstract: [रंग, कलर, कलार, खुशी, काम, आवाज, मदद, बात, पूजा, सजावट, सफाई, मजा, शांति, मेहनत, सादगी,
             दृश्य, नजारा, नाम]
  frequency: [अक्सर, कभी, कभी-कभी, हमेशा, बार-बार, फिर, अब, बाद, पहले]
  sky_weather: [आसमान, आसमां, असमान, आकाश, बादल, सूरज, सूर्य, चांद, तारा, तारे, धूप, हवा, बारिश, अंधेरा]
  generic_time_alone: [समय, टाइम, वक्त, मौसम]     # error only when the span is this single word

row_skip:
  non_hindi_markers: [आहे, आहेत, आणि, मध्ये, दिसत, आहोत]   # any of these tokens -> skipped_non_hindi
  require_devanagari: true                                  # no Devanagari letter -> skipped_no_devanagari

meta_note_patterns:   # transcriber notes; nothing inside may be tagged
  - '\([^)]*\)'
  - 'रुक\s+\S+\s+(कर|के)\s+(\S+\s+)?(बोलता|बोलती|बोला|बोली|कहा)(\s+(है|हैं))?'
  - 'स्पीकर\s+ने\s+विराम\s+लिया(\s+फिर\s+से\s+चालू\s+किया)?'

checks:
  errors:
    E01: MALFORMED_TAG          # unknown/unbalanced/mismatched tag
    E02: NESTED_TAG
    E03: TEXT_MODIFIED          # round-trip invariant broken
    E04: EMPTY_OR_PADDED_SPAN   # empty span or whitespace at span edge
    E05: BAD_BOUNDARY           # tag splits a word (incl. fused 'मंदिरहै'); '-' only after a stutter fragment
    E06: PUNCT_IN_SPAN
    E07: EDGE_POSTPOSITION      # span starts/ends with a postposition or genitive
    E08: HARD_BOUNDARY_INSIDE   # postposition/conjunction/copula/compound postposition inside span
    E09: DETERMINER_IN_SPAN     # span-initial determiner/quantifier (all tags) or numeral (PLACE/OBJECT)
    E10: ADJECTIVE_IN_SPAN      # span-initial descriptive adjective (PLACE/OBJECT)
    E11: NEVER_TAG_HEAD
    E12: CLASS_CONFLICT         # head in class_lexicon with a different tag, or structural part tagged against R4.4
    E13: TAG_IN_META_NOTE
    E14: TAG_IN_SKIPPED_ROW
    E15: REPETITION_NOT_LAST    # in 'X X', only the last X may be tagged
    E16: ENTITIES_MISMATCH      # entities column differs from derive_entities(tagged)
  warnings:
    W01: POSSIBLE_MISSED_TAG    # class_lexicon word left untagged (homographs exempt)
    W02: FUSED_TOKEN            # e.g. 'मंदिरहै' left untagged by rule; report for data cleaning
    W03: META_WORD_TAGGED       # फोटो/चित्र/पिक्चर tagged: confirm it is a physical item in the scene
```
