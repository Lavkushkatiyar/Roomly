from app.db.models.enums import GuestLanguage

CONFIRMATION_RESPONSES = {
    GuestLanguage.ENGLISH: (
        "Your request is being sent to the hotel team. "
        "If you need anything else, please make a new request."
    ),
    GuestLanguage.Hindi: (
        "आपका अनुरोध होटल टीम को भेजा जा रहा है। "
        "अगर आपको किसी और चीज़ की ज़रूरत हो, तो कृपया नया अनुरोध करें।"
    ),
    GuestLanguage.HINGLISH: (
        "Aapka request hotel team ko bheja ja raha hai. "
        "Agar aapko kisi aur cheez ki zaroorat ho, toh kripya naya request karein."
    ),
    GuestLanguage.TAMIL: (
        "உங்கள் கோரிக்கை ஹோட்டல் குழுவிற்கு அனுப்பப்படுகிறது. "
        "வேறு ஏதாவது தேவைப்பட்டால், தயவுசெய்து புதிய கோரிக்கையைத் தொடங்குங்கள்."
    ),
    GuestLanguage.TELUGU: (
        "మీ అభ్యర్థన హోటల్ బృందానికి పంపబడుతోంది. మీకు వేరే ఏదైనా అవసరమైతే, దయచేసి కొత్త అభ్యర్థనను ప్రారంభించండి."
    ),
    GuestLanguage.KANNADA: (
        "ನಿಮ್ಮ ವಿನಂತಿಯನ್ನು ಹೋಟೆಲ್ ತಂಡಕ್ಕೆ ಕಳುಹಿಸಲಾಗುತ್ತಿದೆ. "
        "ಬೇರೆ ಏನಾದರೂ ಬೇಕಿದ್ದರೆ, ದಯವಿಟ್ಟು ಹೊಸ ವಿನಂತಿಯನ್ನು ಪ್ರಾರಂಭಿಸಿ."
    ),
    GuestLanguage.MALAYALAM: (
        "നിങ്ങളുടെ അഭ്യർത്ഥന ഹോട്ടൽ ടീമിന് അയയ്ക്കുകയാണ്. "
        "മറ്റെന്തെങ്കിലും ആവശ്യമുണ്ടെങ്കിൽ, ദയവായി പുതിയ അഭ്യർത്ഥന ആരംഭിക്കുക."
    ),
    GuestLanguage.MARATHI: (
        "आपली विनंती हॉटेल टीमकडे पाठवली जात आहे. आणखी काही हवे असल्यास, कृपया नवीन विनंती करा."
    ),
    GuestLanguage.BENGALI: (
        "আপনার অনুরোধটি হোটেল টিমের কাছে পাঠানো হচ্ছে। "
        "আর কিছু প্রয়োজন হলে, অনুগ্রহ করে নতুন অনুরোধ করুন।"
    ),
    GuestLanguage.GUJARATI: (
        "તમારી વિનંતી હોટેલ ટીમને મોકલવામાં આવી રહી છે. "
        "બીજું કંઈ જરૂરી હોય, તો કૃપા કરીને નવી વિનંતી કરો."
    ),
    GuestLanguage.PUNJABI: (
        "ਤੁਹਾਡੀ ਬੇਨਤੀ ਹੋਟਲ ਟੀਮને ਭੇਜવામાં આવી રહી ਹੈ। "
        "ਹੋਰ ਕੁਝ ਚਾਹੀਦਾ ਹੋਵੇ, ਤਾਂ ਕਿਰਪਾ કરીને ਨਵੀਂ ਬੇਨਤੀ ਕਰੋ।"
    ),
}
CONFIRMATION_RESPONSES[GuestLanguage.PUNJABI] = (
    "ਤੁਹਾਡੀ ਬੇਨਤੀ ਹੋਟਲ ਟੀਮ ਨੂੰ ਭੇਜੀ ਜਾ ਰਹੀ ਹੈ। ਹੋਰ ਕੁਝ ਚਾਹੀਦਾ ਹੋਵੇ, ਤਾਂ ਕਿਰਪਾ ਕਰਕੇ ਨਵੀਂ ਬੇਨਤੀ ਕਰੋ।"
)

CONVERSATION_CLOSING_RESPONSES = {
    GuestLanguage.ENGLISH: (
        "<excited> It was a pleasure assisting you. Have a wonderful day!"
    ),
    GuestLanguage.Hindi: "आपकी सहायता करके अच्छा लगा। आपका दिन शुभ हो!",
    GuestLanguage.HINGLISH: "आपकी मदद करके अच्छा लगा। आपका दिन शुभ हो!",
    GuestLanguage.TAMIL: "உங்களுக்கு உதவியதில் மகிழ்ச்சி. இனிய நாளாக அமையட்டும்!",
    GuestLanguage.TELUGU: "మీకు సహాయం చేయడం ఆనందంగా ఉంది. మీ రోజు శుభంగా ఉండాలి!",
    GuestLanguage.KANNADA: "ನಿಮಗೆ ಸಹಾಯ ಮಾಡಲು ಸಂತೋಷವಾಯಿತು. ನಿಮ್ಮ ದಿನ ಶುಭವಾಗಿರಲಿ!",
    GuestLanguage.MALAYALAM: "നിങ്ങളെ സഹായിച്ചതിൽ സന്തോഷം. നിങ്ങളുടെ ദിവസം ശുഭകരമാകട്ടെ!",
    GuestLanguage.MARATHI: "आपली मदत करताना आनंद झाला. आपला दिवस शुभ जावो!",
    GuestLanguage.BENGALI: "আপনাকে সাহায্য করতে পেরে ভালো লাগল। আপনার দিনটি শুভ হোক!",
    GuestLanguage.GUJARATI: "આપની મદદ કરીને આનંદ થયો. આપનો દિવસ શુભ રહે!",
    GuestLanguage.PUNJABI: "ਤੁਹਾਡੀ ਮਦਦ ਕਰਕੇ ਖੁਸ਼ੀ ਹੋਈ। ਤੁਹਾਡਾ ਦਿਨ ਚੰਗਾ ਲੰਘੇ!",
}

PENDING_CONFIRMATION_RESPONSES = {
    GuestLanguage.ENGLISH: (
        "I still have your request awaiting confirmation. Would you like me to send it?"
    ),
    GuestLanguage.Hindi: "आपका अनुरोध अभी पुष्टि के लिए बाकी है। क्या मैं इसे भेज दूँ?",
    GuestLanguage.HINGLISH: (
        "Aapka request abhi confirmation ke liye pending hai. Kya main ise bhej doon?"
    ),
    GuestLanguage.TAMIL: "உங்கள் கோரிக்கை இன்னும் உறுதிப்படுத்தப்படவில்லை. அதை அனுப்பவா?",
    GuestLanguage.TELUGU: "మీ అభ్యర్థన ఇంకా నిర్ధారణ కోసం వేచి ఉంది. దాన్ని పంపించనా?",
    GuestLanguage.KANNADA: "ನಿಮ್ಮ ವಿನಂತಿಗೆ ಇನ್ನೂ ದೃಢೀಕರಣ ಬೇಕಿದೆ. ಅದನ್ನು ಕಳುಹಿಸಬೇಕೇ?",
    GuestLanguage.MALAYALAM: "നിങ്ങളുടെ അഭ്യർത്ഥനയ്ക്ക് ഇനിയും സ്ഥിരീകരണം ആവശ്യമാണ്. അത് അയയ്ക്കട്ടേ?",
    GuestLanguage.MARATHI: "आपल्या विनंतीला अजून पुष्टी आवश्यक आहे. ती पाठवू का?",
    GuestLanguage.BENGALI: "আপনার অনুরোধটি এখনও নিশ্চিত করা হয়নি। এটি কি পাঠাব?",
    GuestLanguage.GUJARATI: "તમારી વિનંતીની હજી પુષ્ટિ બાકી છે. શું હું તેને મોકલું?",
    GuestLanguage.PUNJABI: "ਤੁਹਾਡੀ ਬੇਨਤੀ ਦੀ ਹਾਲੇ ਪੁਸ਼ਟੀ ਬਾਕੀ ਹੈ। ਕੀ ਮੈਂ ਇਸਨੂੰ ਭੇਜਾਂ?",
}
