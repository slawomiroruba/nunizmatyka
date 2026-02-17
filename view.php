<?php
$id = $_GET['id'] ?? '';
// Security: Use basename to prevent directory traversal
$safeId = basename($id);
$file = __DIR__ . '/data/items/' . $safeId . '.json';
$item = [];
$status = 'new';
$itemFound = false;

if ($safeId && file_exists($file)) {
    $item = json_decode(file_get_contents($file), true);
    $status = $item['status'] ?? 'new';
    $itemFound = true;
}

$statusLabel = 'Nowy';
if ($status === 'researching') $statusLabel = 'Trwa analiza AI...';
if ($status === 'completed') $statusLabel = 'Zidentyfikowano';
?>
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <?php if ($status === 'researching'): ?>
        <meta http-equiv="refresh" content="5">
        <script>console.log("Status: researching. Auto-refresh enabled.");</script>
    <?php endif; ?>
    <title>Szczegóły Monety<?php echo $itemFound ? ' - ' . htmlspecialchars($item['title'] ?? '') : ''; ?></title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; background-color: #f4f4f9; }
        .back-link { display: inline-block; margin-bottom: 20px; text-decoration: none; color: #555; font-weight: bold; }
        .back-link:hover { text-decoration: underline; }
        .container { background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }
        .header { border-bottom: 1px solid #eee; padding-bottom: 20px; margin-bottom: 20px; }
        .header h1 { margin: 0; color: #2c3e50; }
        .meta { color: #888; font-size: 0.9em; margin-top: 5px; }
        .gallery { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 30px; }
        .gallery img { max-width: 100%; height: auto; max-height: 300px; border-radius: 4px; border: 1px solid #ddd; }
        .section { margin-bottom: 30px; }
        .section h2 { font-size: 1.2em; color: #444; border-bottom: 2px solid #f0f0f0; padding-bottom: 10px; margin-bottom: 15px; }
        .data-grid { display: grid; grid-template-columns: 150px 1fr; gap: 10px; }
        .label { font-weight: bold; color: #555; }
        .value { color: #333; }
        .status-badge { display: inline-block; padding: 5px 10px; border-radius: 4px; font-size: 0.85em; font-weight: bold; }
        .status-badge.new { background: #e2e3e5; color: #383d41; }
        .status-badge.researching { background: #fff3cd; color: #856404; }
        .status-badge.completed { background: #d4edda; color: #155724; }
    </style>
</head>
<body>
    <a href="index.php" class="back-link">← Powrót do listy</a>

    <div class="container">
        <?php
        if (!$itemFound) {
            echo "<h1>Nie znaleziono przedmiotu</h1>";
        } else {
            echo "<div class='header'>";
            echo "<h1>" . htmlspecialchars($item['title'] ?? 'Bez tytułu') . "</h1>";
            echo "<div class='meta'>Dodano: " . ($item['created_at'] ?? 'Nieznana data') . " <span class='status-badge $status'>$statusLabel</span></div>";
            echo "</div>";

            // Images
            echo "<div class='gallery'>";
            if (!empty($item['images'])) {
                foreach ($item['images'] as $img) {
                    echo "<a href='uploads/" . htmlspecialchars($img) . "' target='_blank'><img src='uploads/" . htmlspecialchars($img) . "' alt='Zdjęcie monety'></a>";
                }
            } else {
                echo "<p>Brak zdjęć</p>";
            }
            echo "</div>";

            // Description
            echo "<div class='section'>";
            echo "<h2>Opis Użytkownika</h2>";
            echo "<p>" . nl2br(htmlspecialchars($item['description'] ?? 'Brak opisu')) . "</p>";
            echo "</div>";

            // Research Results
            if (!empty($item['research_notes']) && is_array($item['research_notes'])) {
                $notes = $item['research_notes'];
                echo "<div class='section' style='background: #f9fbfd; padding: 15px; border-radius: 5px; border: 1px solid #e1e4e8;'>";
                echo "<h2>Wyniki Analizy AI</h2>";
                echo "<div class='data-grid'>";
                
                if (isset($notes['identified_as'])) echo "<div class='label'>Identyfikacja:</div><div class='value'><strong>{$notes['identified_as']}</strong></div>";
                if (isset($notes['variety'])) echo "<div class='label'>Odmiana:</div><div class='value'>{$notes['variety']}</div>";
                if (isset($notes['composition'])) echo "<div class='label'>Materiał:</div><div class='value'>{$notes['composition']}</div>";
                if (isset($notes['weight_standard'])) echo "<div class='label'>Specyfikacja:</div><div class='value'>{$notes['weight_standard']}</div>";
                if (isset($notes['grade_estimation'])) echo "<div class='label'>Stan (ocena AI):</div><div class='value' style='color: #d63384; font-weight: 500;'>{$notes['grade_estimation']}</div>";
                if (isset($notes['market_value_range'])) echo "<div class='label'>Wycena (PLN):</div><div class='value' style='color: #28a745; font-weight: bold; font-size: 1.1em;'>{$notes['market_value_range']}</div>";
                if (isset($notes['numista_url'])) echo "<div class='label'>Katalog Numista:</div><div class='value'><a href='{$notes['numista_url']}' target='_blank' style='color: #007bff; text-decoration: none;'>Otwórz stronę ↗</a></div>";
                echo "</div>"; // End grid

                if (isset($notes['notes'])) {
                    echo "<p style='margin-top: 15px; font-style: italic;'>" . htmlspecialchars($notes['notes']) . "</p>";
                }
                echo "</div>";
            } else if ($status === 'researching') {
                echo "<div class='section'>";
                echo "<h2>Analiza w toku...</h2>";
                echo "<p>AI przetwarza zdjęcia i szuka informacji w bazach danych. Odśwież stronę za chwilę.</p>";
                echo "</div>";
            }

            // Button to Re-analyze (available if not currently researching)
            if ($status !== 'researching') {
                echo "<div style='margin-top: 30px; border-top: 1px solid #eee; padding-top: 20px;'>";
                echo "<h3>Niezadowolony z wyniku?</h3>";
                echo "<p style='font-size: 0.9em; color: #666;'>Jeśli AI źle rozpoznało monetę lub chcesz spróbować ponownie po aktualizacji klucza:</p>";
                echo "<form action='process.php' method='POST'>";
                echo "<input type='hidden' name='action' value='reanalyze'>";
                echo "<input type='hidden' name='id' value='" . htmlspecialchars($safeId) . "'>";
                echo "<button type='submit' style='background: #6c757d; color: white; border: none; padding: 10px 15px; border-radius: 4px; cursor: pointer; font-size: 1em;'>↻ Ponów Analizę AI</button>";
                echo "</form>";
                echo "</div>";
            }
        }
        ?>
    </div>
</body>
</html>