<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dodaj Monetę / Banknot</title>
    <style>
        body { font-family: sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; }
        input[type="text"], textarea { width: 100%; padding: 10px; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box; }
        .submit-btn { background: #28a745; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        .back-link { display: inline-block; margin-bottom: 20px; text-decoration: none; color: #333; }
    </style>
</head>
<body>
    <a href="index.php" class="back-link">← Powrót do listy</a>

    <h1>Opisz co wiesz o tej monecie</h1>
    
    <form action="process.php" method="POST" enctype="multipart/form-data">
        <div class="form-group">
            <label>Zdjęcia (możesz wybrać wiele):</label>
            <input type="file" name="images[]" multiple accept="image/*" required>
        </div>

        <div class="form-group">
            <label>Dodatkowy opis (co wiesz o przedmiocie):</label>
            <textarea name="description" rows="6" placeholder="Np. Moneta znaleziona u dziadka, rocznik 1923, napis LIBERTY..."></textarea>
        </div>
        
        <input type="hidden" name="action" value="add_item">

        <button type="submit" class="submit-btn" id="submitBtn">Rozpocznij Research 🔍</button>
    </form>
    
    <div id="loader" style="display:none; text-align:center; margin-top: 20px; color: #666;">
        Przetwarzanie i zapisywanie...
    </div>

    <script>
        document.querySelector('form').onsubmit = function() {
            document.getElementById('submitBtn').disabled = true;
            document.getElementById('submitBtn').innerHTML = 'Wysyłanie...';
            document.getElementById('loader').style.display = 'block';
        };
    </script>
</body>
</html>