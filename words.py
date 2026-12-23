"""The words of the site in Danish and English."""

MONTHS = {
    "da": ["januar", "februar", "marts", "april", "maj", "juni", "juli", "august", "september", "oktober", "november", "december"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
}
LANGUAGES = {
    "da": {"da": "dansk", "de": "tysk", "en": "engelsk", "fr": "fransk", "sv": "svensk", "nl": "nederlandsk", "it": "italiensk",
           "es": "spansk", "no": "norsk"},
    "en": {"da": "Danish", "de": "German", "en": "English", "fr": "French", "sv": "Swedish", "nl": "Dutch", "it": "Italian",
           "es": "Spanish", "no": "Norwegian"},
}
WORDS = {
    "da": {
        "site": "H.C. Andersens breve", "description": "Breve til og fra H.C. Andersen, med oplysninger og transskriptioner fra Brevbasen",
        "skip": "Gå til indhold", "menu": "Hovedmenu", "other": "en", "other_name": "English",
        "letters": "Breve", "persons": "Personer", "full_text": "Søg i teksterne", "about_site": "Om sitet",
        "centre": "H.C. Andersen Centret", "rights": "Alle rettigheder forbeholdes.", "new_tab": " (åbner i nyt faneblad)",
        # A letter
        "letter": "Brev", "to_word": "til", "from": "Fra", "to": "Til", "date": "Dato", "undated": "Uden dato", "unknown": "ukendt",
        "place": "Sted", "language": "Sprog", "original": "Originalen hos", "text_from": "Tekst fra",
        "bibliography": "En trykt udgave, som endnu ikke er oplyst her", "facsimile": "Faksimile findes hos", "museum": "Museum Odense",
        "museum_link": "Se i samlingen", "about": "Om brevet", "notes": "De små tal er henvisninger til noter, som endnu ikke er med her.",
        "cite": "Henvis til brevet", "facts": "Oplysninger om brevet", "previous": "Forrige", "next": "Næste", "correspondence": "Samme brevveksling",
        "state_none": "Brevets tekst er ikke transskriberet i Brevbasen.",
        "state_withheld": "Der findes en transskription, men den er ikke offentlig.",
        "state_pointer": "Brevet har ikke sin egen tekst her. Brevbasen henviser i stedet:",
        # Lists
        "letters_intro": "Alle breve i Brevbasen, år for år", "by_year": "Breve år for år", "all_years": "Alle år", "letters_from": "Breve fra",
        "undated_letters": "Breve uden dato", "letter_one": "brev", "letter_many": "breve", "no_text": "uden tekst",
        "persons_intro": "Alle, der har skrevet eller modtaget breve i Brevbasen. Tallet efter navnet er antallet af breve.",
        "person": "Person", "correspondents": "Brevvekslinger", "sent_one": "brev sendt", "sent": "breve sendt",
        "received_one": "brev modtaget", "received": "breve modtaget", "largest": "De største brevvekslinger",
        # The filter
        "filter_name": "Navn på afsender eller modtager", "role": "Personen er", "role_any": "Uanset rolle", "role_from": "Afsender",
        "role_to": "Modtager", "year_from": "Fra år", "year_to": "Til år", "all_languages": "Alle sprog", "all_places": "Alle steder",
        "text": "Tekst", "all_letters": "Alle breve", "with_text": "Med tekst", "without_text": "Uden tekst", "reset": "Nulstil",
        "more": "Vis flere", "some": "Viser %1 af %2 breve", "none": "Ingen breve passer til dit valg",
        # The search
        "search_intro": "Søg i de %1 breve, der har tekst. Andersen og hans samtid staver efter datidens regler: prøv også fx »Kjøbenhavn« og »gaae«. "
                        "Sæt en vending i anførselstegn for at finde den ordret.",
        "search_noscript": "Søgningen kræver JavaScript. Uden kan du finde breve efter år under »Breve« og efter navn under »Personer«.",
        "search_words": "Søgeord", "period": "Periode", "all_periods": "Hele perioden", "decade": "%1’erne", "sort": "Sortér efter",
        "by_relevance": "Relevans", "oldest": "Ældste først", "newest": "Nyeste først", "found": "%1 breve", "found_one": "1 brev",
        "nothing": "Ingen breve indeholder det, du søger", "failed": "Søgningen kunne ikke hentes. Prøv at genindlæse siden.",
        "also_try": "Andre stavemåder:",
    },
    "en": {
        "site": "The Letters of Hans Christian Andersen",
        "description": "Letters to and from Hans Christian Andersen, with facts and transcriptions from Brevbasen",
        "skip": "Skip to content", "menu": "Main menu", "other": "da", "other_name": "Dansk",
        "letters": "Letters", "persons": "People", "full_text": "Search the texts", "about_site": "About the site",
        "centre": "Hans Christian Andersen Centre", "rights": "All rights reserved.", "new_tab": " (opens in a new tab)",
        "letter": "Letter", "to_word": "to", "from": "From", "to": "To", "date": "Date", "undated": "Undated", "unknown": "unknown",
        "place": "Place", "language": "Language", "original": "Original held by", "text_from": "Text from",
        "bibliography": "A printed edition, not yet named here", "facsimile": "Facsimile held by", "museum": "Museum Odense",
        "museum_link": "See it in the collection", "about": "About the letter",
        "notes": "The small numbers refer to notes that are not included yet.",
        "cite": "Cite this letter", "facts": "Facts about the letter", "previous": "Previous", "next": "Next", "correspondence": "Same correspondence",
        "state_none": "The text of this letter has not been transcribed in Brevbasen.",
        "state_withheld": "There is a transcription, but it is not public.",
        "state_pointer": "This letter has no text of its own here. Brevbasen refers to (in Danish):",
        "letters_intro": "All letters in Brevbasen, year by year", "by_year": "Letters by year", "all_years": "All years", "letters_from": "Letters from",
        "undated_letters": "Undated letters", "letter_one": "letter", "letter_many": "letters", "no_text": "no text",
        "persons_intro": "Everyone who wrote or received a letter in Brevbasen. The number after a name is the number of letters.",
        "person": "Person", "correspondents": "Correspondents", "sent_one": "letter sent", "sent": "letters sent",
        "received_one": "letter received", "received": "letters received", "largest": "The largest correspondences",
        "filter_name": "Name of sender or recipient", "role": "The person is", "role_any": "Either", "role_from": "Sender",
        "role_to": "Recipient", "year_from": "From year", "year_to": "To year", "all_languages": "All languages", "all_places": "All places",
        "text": "Text", "all_letters": "All letters", "with_text": "With text", "without_text": "Without text", "reset": "Reset",
        "more": "Show more", "some": "Showing %1 of %2 letters", "none": "No letters match your choice",
        "search_intro": "Search the %1 letters that have a text. The texts are in their original languages, most of them in Danish with the spelling of "
                        "the time: try “Kjøbenhavn” for København. Put a phrase in quotation marks to find it word for word.",
        "search_noscript": "The search needs JavaScript. Without it you can find letters by year under “Letters” and by name under “People”.",
        "search_words": "Words", "period": "Period", "all_periods": "The whole period", "decade": "%1s", "sort": "Sort by",
        "by_relevance": "Relevance", "oldest": "Oldest first", "newest": "Newest first", "found": "%1 letters", "found_one": "1 letter",
        "nothing": "No letters contain what you are looking for", "failed": "The search could not be loaded. Try reloading the page.",
        "also_try": "Other spellings:",
    },
}
