1. Run server: uv run fastapi dev

### Testing using devtools console ###

```javascript
fetch('http://127.0.0.1:8000/amman-catering-equipment')
  .then(res => res.json())
  .then(data => console.log(data))
  .catch(error => console.log('Error:', error));
```

