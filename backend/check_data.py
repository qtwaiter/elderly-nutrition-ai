import json

data = json.load(open('data/ingredients.json'))
print('total ingredients:', len(data.get('ingredients', [])))
print('first 3:', data.get('ingredients', [])[:3])
