from app import extract
from eval import load_case

text = load_case("A")["quotation"]
print("--- DOCUMENT ---\n" + text)
result = extract.extract_llm(text, debug=True)
print("\nFINAL FIELDS KEPT:")
for k, v in result.items():
    print(" ", k, "->", v)
