"""Chat assistant: uses the Claude API if ANTHROPIC_API_KEY is set, otherwise built-in answers."""
import json, os, re, urllib.request

# (keywords, answer)
KNOWLEDGE = [
    ("url shortener shortening shortner", "A URL shortener maps a long link to a short code. Opening the short link looks up the code and redirects you to the original address."),
    ("create make shorten use new link", "Paste a full http:// or https:// link in the box at the top, then press Shorten. A custom alias and expiry are optional."),
    ("alias custom name", "A custom alias is your own short name, such as /python. Use 3-30 letters, numbers, - or _. Each alias can be taken only once."),
    ("expiry expire expires expiration days", "You can set a link to expire after 1-365 days. Leave the box empty to keep it. Expired links show 'not found'."),
    ("analytics stats statistics clicks count track dashboard", "Enter a short code in Analytics to see total clicks, clicks by date, device and country."),
    ("country unknown location", "Country comes from a CloudFront header on AWS. On your laptop it shows as Unknown."),
    ("architecture aws cloud serverless design stack", "The flow is Browser, CloudFront, API Gateway, Lambda (Python), then DynamoDB. It is serverless, so there are no servers to manage."),
    ("lambda function", "AWS Lambda runs the Python code only when a request arrives."),
    ("dynamodb database storage store data", "DynamoDB stores two tables: one for links and one for clicks. Locally, data is kept in memory and lost on restart."),
    ("301 302 redirect redirection", "This project uses a 302 (temporary) redirect. Browsers cache a 301, so repeat clicks might not be counted."),
    ("code generate generated random collision unique", "Codes are 6 random letters and digits, about 56.8 billion combinations. If a code already exists, a new one is generated."),
    ("security safe phishing malware limitation limitations future", "Only http and https links are accepted. There is no login or phishing check yet; both are good future work."),
    ("hello hi hey help", "Hi! Ask me about creating links, aliases, expiry, analytics or how this project works."),
]
SYSTEM = ("You are the help assistant of a student URL shortener project. Answer only questions about "
          "URL shorteners and this project, in under 80 words, in plain text.\n\nProject facts:\n"
          + "\n".join(answer for _, answer in KNOWLEDGE[:-1]))


def offline_answer(question):
    words = set(re.findall(r"[a-z0-9]+", question.lower()))
    score, answer = max(((len(words & set(k.split())), a) for k, a in KNOWLEDGE), key=lambda x: x[0])
    return answer if score else "I only know about URL shorteners and this project. Try asking about aliases, expiry, analytics or the architecture."


def ai_answer(question, key):
    request = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({"model": os.environ.get("CHAT_MODEL", "claude-haiku-5-5"), "max_tokens": 300,
                         "system": SYSTEM, "messages": [{"role": "user", "content": question}]}).encode(),
        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(request, timeout=8) as response:
        blocks = json.load(response)["content"]
    return "".join(b["text"] for b in blocks if b["type"] == "text").strip()


def answer(question):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        try:
            text = ai_answer(question, key)
            if text:
                return {"answer": text, "source": "ai"}
        except Exception as error:  # any API problem falls back to built-in answers
            print("AI request failed:", error)
    return {"answer": offline_answer(question), "source": "built-in"}
