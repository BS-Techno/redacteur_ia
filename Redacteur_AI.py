import requests
from openai import OpenAI
import customtkinter as ctk
from datetime import datetime, timedelta
import threading
import webbrowser
from tkinter import filedialog
import os
from dotenv import load_dotenv
import feedparser
import urllib.parse  # <-- nécessaire pour encoder les URLs

# --- LOAD ENV ---
load_dotenv()
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=OPENAI_API_KEY)

# --- THEMES ---
THEMES = {
    "Innovation Informatique": "intelligence artificielle OR AI OR informatique",
    "Investissement Immobilier": "investissement immobilier OR real estate investment",
    "Rénovation de Maison": "rénovation énergétique OR home renovation"
}

# --- GOOGLE NEWS FETCH ---
def fetch_google_news(query):
    query_encoded = urllib.parse.quote(query)  # <-- encode les caractères spéciaux
    url = f"https://news.google.com/rss/search?q={query_encoded}&hl=fr&gl=FR&ceid=FR:fr"
    feed = feedparser.parse(url)

    articles = []
    for entry in feed.entries[:10]:
        articles.append({
            "title": entry.title,
            "description": entry.summary if "summary" in entry else "",
            "url": entry.link,
            "theme": "Google News",
            "lang": "FR"
        })
    return articles


class NewsApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("BS-Technologie | Veille Innovation & Immobilier 2026")
        self.geometry("1000x850")

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.articles_data = []
        self.checkboxes = []
        self.last_analysis = ""

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # HEADER
        self.header_label = ctk.CTkLabel(
            self,
            text="Générateur d'Articles Stratégiques",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.header_label.grid(row=0, column=0, padx=20, pady=20)

        # RESULT AREA
        self.result_area = ctk.CTkScrollableFrame(self)
        self.result_area.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")

        # CONTROL BAR
        self.control_frame = ctk.CTkFrame(self)
        self.control_frame.grid(row=2, column=0, padx=20, pady=20, sticky="ew")

        self.refresh_button = ctk.CTkButton(
            self.control_frame,
            text="Actualiser les News",
            command=self.start_fetch_thread
        )
        self.refresh_button.pack(side="left", padx=10)

        self.style_menu = ctk.CTkOptionMenu(
            self.control_frame,
            values=["Grand Public", "Professionnel", "Technique"]
        )
        self.style_menu.pack(side="left", padx=10)
        self.style_menu.set("Grand Public")

        self.export_button = ctk.CTkButton(
            self.control_frame,
            text="Exporter .txt",
            command=self.export_to_file,
            state="disabled"
        )
        self.export_button.pack(side="left", padx=10)

        self.loader_label = ctk.CTkLabel(self, text="")
        self.loader_label.grid(row=3, column=0)

    # EXPORT
    def export_to_file(self):
        if not self.last_analysis:
            return

        file_path = filedialog.asksaveasfilename(defaultextension=".txt")
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(self.last_analysis)

    # THREAD START
    def start_fetch_thread(self):
        self.refresh_button.configure(state="disabled")
        self.clear_results()
        threading.Thread(target=self.fetch_articles, daemon=True).start()

    # FETCH NEWS
    def fetch_articles(self):
        try:
            all_articles = []
            week_ago = datetime.now() - timedelta(days=7)
            from_date = week_ago.strftime('%Y-%m-%d')

            for theme, query in THEMES.items():

                # NewsAPI
                url = (
                    "https://newsapi.org/v2/everything?"
                    f"q={query}&from={from_date}&language=fr&sortBy=relevancy"
                    f"&pageSize=10&apiKey={NEWS_API_KEY}"
                )

                res = requests.get(url).json()
                if res.get("status") == "ok":
                    for article in res.get("articles", []):
                        if article.get("title"):
                            article["theme"] = theme
                            article["lang"] = "FR"
                            all_articles.append(article)

                # Google News
                google_articles = fetch_google_news(query)
                for g in google_articles:
                    g["theme"] = theme
                all_articles.extend(google_articles)

            # REMOVE DUPLICATES
            unique_articles = {a["title"]: a for a in all_articles}.values()
            self.articles_data = list(unique_articles)[:25]
            self.after(0, self.display_article_choices)

        except Exception as e:
            self.after(0, lambda e=e: self.show_error(str(e)))
        finally:
            self.after(0, lambda: self.refresh_button.configure(state="normal"))

    # DISPLAY ARTICLES
    def display_article_choices(self):
        self.clear_results()
        self.checkboxes = []

        for article in self.articles_data:
            frame = ctk.CTkFrame(self.result_area)
            frame.pack(fill="x", padx=10, pady=5)

            var = ctk.BooleanVar()
            cb = ctk.CTkCheckBox(
                frame,
                text=f"[{article['lang']}] [{article['theme']}] {article['title']}",
                variable=var
            )
            cb.pack(side="left", padx=10)

            btn = ctk.CTkButton(
                frame,
                text="Lire",
                width=60,
                command=lambda u=article["url"]: webbrowser.open(u)
            )
            btn.pack(side="right", padx=10)

            self.checkboxes.append((var, article))

        ctk.CTkButton(
            self.result_area,
            text="GÉNÉRER ARTICLE IA",
            command=self.start_analysis_thread
        ).pack(pady=20)

    # START AI THREAD
    def start_analysis_thread(self):
        selected = [a for var, a in self.checkboxes if var.get()]
        if not selected:
            self.show_error("Sélectionnez au moins un article")
            return

        self.loader_label.configure(text="L'IA analyse et rédige l'article...")
        threading.Thread(target=self.analyze_selected, args=(selected,), daemon=True).start()

    # AI ANALYSIS
    def analyze_selected(self, selected):
        style = self.style_menu.get()
        if "Grand Public" in style:
            instruct = "Tu es vulgarisateur. Utilise des mots simples et des analogies."
        elif "Professionnel" in style:
            instruct = "Tu es journaliste économique. Sois précis et structuré."
        else:
            instruct = "Tu es un expert technique. Analyse avec précision."

        content_input = "\n".join([f"{a['title']} : {a['description']}" for a in selected])
        prompt_system = f"{instruct}\nRédige un article structuré en FRANÇAIS."

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": prompt_system},
                    {"role": "user", "content": content_input}
                ],
                temperature=0.3
            )
            self.last_analysis = response.choices[0].message.content
            self.after(0, lambda: self.show_analysis(self.last_analysis))
        except Exception as e:
            self.after(0, lambda e=e: self.show_error(str(e)))
        finally:
            self.after(0, lambda: self.loader_label.configure(text=""))

    # SHOW ARTICLE
    def show_analysis(self, text):
        self.clear_results()
        self.export_button.configure(state="normal")

        textbox = ctk.CTkTextbox(self.result_area, wrap="word", font=("Arial", 14), height=600)
        textbox.pack(fill="both", expand=True, padx=10, pady=10)
        textbox.insert("0.0", text)

    def clear_results(self):
        for widget in self.result_area.winfo_children():
            widget.destroy()

    def show_error(self, message):
        self.loader_label.configure(text=message, text_color="red")


if __name__ == "__main__":
    app = NewsApp()
    app.mainloop()