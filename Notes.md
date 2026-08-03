- Content Agent --> Writes Website Content from given content and structure
- SEO/GEO Agent --> Writes GEO/SEO optimized content
- Analyse & Create .html from image file agent
- Analyse & Create .jons structure elements from image file agent
- Research Agent?
- Create Strcuture Agent --> gets instructiosn, content for a website, and allowed elements and creates a website structure

Agents werden jeweils als Modul angelegt mit einer tools.py die Code Tools des AGents enthält die er benutzen kann, einer instructions.json die die System Prompt enthält, einer config.py die die Konfiguration des Agents enthält (Modell, API Key, etc.) und einer agent.py die die Logik des Agents implementiert und ihn nach außen exposed.


Prozess für Content Pipeline
Content wird geschrieben:
    - In: Content und Structure Input
    - Out: Website_Content.md als Markdown

Website_Content.md wird auf SEO & GEO Compatibility geprüft
- Fragen wie benatwortet werden müssen:
    - Ist die richtige Sprache (wie bei Wettbewerbern genutzt worden)


Was aus den Notizen ersichtlich sein sollte (für Tim):
    - Für wen ist die Seite hauptsächlich (Personas)
    - Welche Infos sollen auf der Seite stehen, bzw. welche Fragen sollen beantwortet werden?
    - Was muss unbedingt auf der Seite stehen?
    - 