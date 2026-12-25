export type Language =
  | "english" | "hinglish" | "hindi" | "telugu" | "tamil" | "kannada"
  | "malayalam" | "marathi" | "bengali" | "gujarati" | "punjabi" | "odia";

/** Every language a mentor speaks, with the replies to suggest in it. `dare` accepts the mentor’s dare. */
export const LANGUAGES: { value: Language; code: string; label: string; note?: string; dare: string; ask: string; chips: string[] }[] = [
  { value: "english", code: "en", label: "English", dare: "Watch me", ask: "What’s today’s mission?", chips: ["I’ll start tomorrow", "Not in the mood", "I had no time", "I don’t think I can do it", "My knee hurts"] },
  { value: "hinglish", code: "hi-Latn", label: "Hinglish", note: "Hindi + English", dare: "देखते जाओ, अभी start", ask: "आज का mission क्या है?", chips: ["कल से pakka", "Mood नहीं है यार", "Time नहीं मिला", "मुझसे नहीं होगा", "Knee में pain है"] },
  { value: "hindi", code: "hi-IN", label: "हिन्दी", note: "Hindi", dare: "देखते जाओ, अभी शुरू", ask: "आज का मिशन क्या है?", chips: ["कल से पक्का", "आज मन नहीं है", "समय नहीं मिला", "मुझसे नहीं होगा", "घुटने में दर्द है"] },
  { value: "telugu", code: "te-IN", label: "తెలుగు", note: "Telugu", dare: "చూస్తూ ఉండు, చేసి చూపిస్తా", ask: "ఈరోజు మిషన్ ఏంటి?", chips: ["రేపటి నుంచి పక్కా", "ఈరోజు మూడ్ లేదు", "టైమ్ దొరకలేదు", "ఇది నేను చేయలేనేమో", "మోకాలు నొప్పిగా ఉంది"] },
  { value: "tamil", code: "ta-IN", label: "தமிழ்", note: "Tamil", dare: "பார்த்துட்டே இரு, செஞ்சு காட்றேன்", ask: "இன்னைக்கு மிஷன் என்ன?", chips: ["இன்னைக்கு வேண்டாம், நாளைல இருந்து பக்கா", "இன்னைக்கு வொர்க்அவுட் பண்ண மூடு இல்லை", "நேரம் கிடைக்கல", "என்னால முடியாதோன்னு தோணுது", "முட்டி வலிக்குது"] },
  { value: "kannada", code: "kn-IN", label: "ಕನ್ನಡ", note: "Kannada", dare: "ನೋಡ್ತಾ ಇರು, ಮಾಡಿ ತೋರಿಸ್ತೀನಿ", ask: "ಇವತ್ತಿನ ಮಿಷನ್ ಏನು?", chips: ["ನಾಳೆಯಿಂದ ಪಕ್ಕಾ", "ಇವತ್ತು ಮೂಡ್ ಇಲ್ಲ", "ಟೈಮ್ ಸಿಗಲಿಲ್ಲ", "ನನ್ನಿಂದ ಆಗಲ್ಲ ಅನ್ಸುತ್ತೆ", "ಮಂಡಿ ನೋವಿದೆ"] },
  { value: "malayalam", code: "ml-IN", label: "മലയാളം", note: "Malayalam", dare: "നോക്കിക്കോ, ചെയ്ത് കാണിക്കാം", ask: "ഇന്നത്തെ മിഷൻ എന്താ?", chips: ["നാളെ മുതൽ ഉറപ്പ്", "ഇന്ന് മൂഡ് ഇല്ല", "സമയം കിട്ടിയില്ല", "എന്നെക്കൊണ്ട് പറ്റില്ലെന്ന് തോന്നുന്നു", "മുട്ട് വേദനിക്കുന്നു"] },
  { value: "marathi", code: "mr-IN", label: "मराठी", note: "Marathi", dare: "बघत राहा, करूनच दाखवू", ask: "आजचं मिशन काय आहे?", chips: ["उद्यापासून नक्की", "आज मूड नाही", "वेळच मिळाला नाही", "मला जमणार नाही बहुतेक", "गुडघा दुखतोय"] },
  { value: "bengali", code: "bn-IN", label: "বাংলা", note: "Bengali", dare: "দেখতে থাকো, করে দেখাচ্ছি", ask: "আজকের মিশন কী?", chips: ["আজ না, কাল থেকে পাক্কা", "আজ মুড নেই", "সময় পাইনি", "আমার দ্বারা হবে না মনে হয়", "হাঁটুতে ব্যথা"] },
  { value: "gujarati", code: "gu-IN", label: "ગુજરાતી", note: "Gujarati", dare: "જોતા રહો, કરી બતાવું છું", ask: "આજનું મિશન શું છે?", chips: ["કાલથી પાક્કું", "આજે મૂડ નથી", "સમય ન મળ્યો", "મારાથી નહીં થાય એવું લાગે છે", "ઘૂંટણ દુખે છે"] },
  { value: "punjabi", code: "pa-IN", label: "ਪੰਜਾਬੀ", note: "Punjabi", dare: "ਵੇਖਦੇ ਜਾਓ, ਹੁਣੇ ਕਰਕੇ ਵਿਖਾਵਾਂਗੇ", ask: "ਅੱਜ ਦਾ ਮਿਸ਼ਨ ਕੀ ਹੈ?", chips: ["ਕੱਲ੍ਹ ਤੋਂ ਪੱਕਾ", "ਅੱਜ ਮੂਡ ਨਹੀਂ", "ਸਮਾਂ ਨਹੀਂ ਮਿਲਿਆ", "ਲੱਗਦਾ ਮੈਥੋਂ ਨਹੀਂ ਹੋਣਾ", "ਗੋਡਾ ਦੁਖਦਾ ਹੈ"] },
  { value: "odia", code: "or-IN", label: "ଓଡ଼ିଆ", note: "Odia", dare: "ଦେଖୁଥାଅ, କରି ଦେଖାଇବି", ask: "ଆଜିର ମିଶନ କ'ଣ?", chips: ["ଆଜି ନୁହେଁ, କାଲିଠୁ ପକ୍କା", "ଆଜି ମୁଡ୍ ନାହିଁ", "ସମୟ ମିଳିଲା ନାହିଁ", "ମୋ ଦ୍ୱାରା ହେବନି ଲାଗୁଛି", "ଆଣ୍ଠୁ ବିନ୍ଧୁଛି"] },
];
export const languageOf = (value: Language) => LANGUAGES.find((language) => language.value === value)!;
