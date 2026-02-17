<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Numizmatyka - Dashboard</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 1000px; margin: 0 auto; padding: 20px; background-color: #f4f4f9; }
        .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 30px; border-bottom: 2px solid #ddd; padding-bottom: 20px; }
        h1 { color: #2c3e50; margin: 0; }
        .btn { background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold; transition: background 0.3s; }
        .btn:hover { background: #0056b3; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 20px; }
        .card { background: white; border: 1px solid #eee; padding: 15px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); transition: transform 0.2s; display: flex; flex-direction: column; overflow: hidden; position: relative;}
        .card:hover { transform: translateY(-5px); box-shadow: 0 5px 15px rgba(0,0,0,0.1); }
        .card-img-container { width: 100%; height: 200px; overflow: hidden; border-radius: 4px; margin-bottom: 15px; background-color: #f8f9fa; display: flex; align-items: center; justify-content: center; }
        .card-img { width: 100%; height: 100%; object-fit: cover; }
        .card h3 { margin: 0 0 10px 0; font-size: 1.1em; color: #333; }
        .card p { color: #666; font-size: 0.9em; flex-grow: 1; margin-bottom: 15px; line-height: 1.4; }
        .status-badge { font-size: 0.75em; font-weight: bold; padding: 4px 8px; border-radius: 4px; display: inline-block; position: absolute; top: 10px; right: 10px; z-index: 10; text-transform: uppercase; letter-spacing: 0.5px; }
        .status-badge.new { background: #e2e3e5; color: #383d41; }
        .status-badge.researching { background: #fff3cd; color: #856404; }
        .status-badge.completed { background: #d4edda; color: #155724; }
        .card-footer { margin-top: auto; border-top: 1px solid #f1f1f1; padding-top: 15px; text-align: right; }
        .details-link { color: #007bff; text-decoration: none; font-size: 0.9em; font-weight: 600; }
        .details-link:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Moja Kolekcja Numizmatyczna</h1>
        <a href="add.php" class="btn">+ Dodaj Nowy</a>
    </div>

    <div class="grid">
        <?php
        $dataDir = __DIR__ . '/data/items/';
        $files = glob($dataDir . '*.json');
        
        if (empty($files)) {
            echo "<div style='grid-column: 1/-1; text-align: center; padding: 40px; color: #888; background: #fff; border-radius: 10px;'><h3>Twoja kolekcja jest pusta</h3><p>Kliknij przycisk powyżej, aby dodać pierwszą monetę.</p></div>";
        } else {
            // Sort by file modification time (newest first)
            usort($files, function($a, $b) {
                return filemtime($b) - filemtime($a);
            });

            foreach ($files as $file) {
                $jsonContent = file_get_contents($file);
                $item = json_decode($jsonContent, true);
                
                if (!$item) continue;
                
                $id = $item['id'];
                $title = isset($item['title']) ? htmlspecialchars($item['title']) : 'Bez tytułu';
                $desc = isset($item['description']) ? htmlspecialchars(substr($item['description'], 0, 100)) . (strlen($item['description']) > 100 ? '...' : '') : '';
                $status = isset($item['status']) ? $item['status'] : 'new';
                
                // Image handling
                $imgSrc = 'https://via.placeholder.com/300x200?text=Brak+Zdjecia';
                if (!empty($item['images']) && is_array($item['images'])) {
                    $firstImage = $item['images'][0];
                    if (file_exists(__DIR__ . '/uploads/' . $firstImage)) {
                        $imgSrc = 'uploads/' . htmlspecialchars($firstImage);
                    }
                }
                
                // Status label
                $statusLabel = 'Nowy';
                if ($status === 'researching') $statusLabel = 'Analiza...';
                if ($status === 'completed') $statusLabel = 'Zidentyfikowano';

                echo "<div class='card'>";
                echo "<span class='status-badge $status'>$statusLabel</span>";
                echo "<div class='card-img-container'>";
                echo "<img src='$imgSrc' alt='$title' class='card-img' loading='lazy'>";
                echo "</div>";
                echo "<h3>$title</h3>";
                echo "<p>$desc</p>";
                echo "<div class='card-footer'>";
                echo "<a href='view.php?id=$id' class='details-link'>Zobacz szczegóły &rarr;</a>";
                echo "</div>";
                echo "</div>";
            }
        }
        ?>
    </div>
</body>
</html>
