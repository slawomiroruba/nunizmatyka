<?php
// numizmatyka/process.php

// Ensure directories exist
$uploadDir = __DIR__ . '/uploads/';
$dataDir = __DIR__ . '/data/items/';

if (!file_exists($uploadDir)) mkdir($uploadDir, 0755, true);
if (!file_exists($dataDir)) mkdir($dataDir, 0755, true);

if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_POST['action']) && $_POST['action'] === 'add_item') {
    
    // Generate unique ID
    $itemId = uniqid('coin_');
    $timestamp = date('Y-m-d H:i:s');
    
    // Process Images
    $uploadedImages = [];
    if (!empty($_FILES['images']['name'][0])) {
        foreach ($_FILES['images']['name'] as $key => $imageName) {
            $tmpName = $_FILES['images']['tmp_name'][$key];
            if ($tmpName && is_uploaded_file($tmpName)) {
                // Security: Verify MIME type
                $finfo = new finfo(FILEINFO_MIME_TYPE);
                $mime = $finfo->file($tmpName);
                $allowedMimeTypes = ['image/jpeg', 'image/png', 'image/webp'];

                if (!in_array($mime, $allowedMimeTypes)) {
                    continue; // Skip invalid files
                }

                $ext = pathinfo($imageName, PATHINFO_EXTENSION);
                $newFilename = $itemId . '_' . ($key + 1) . '.' . $ext;
                $targetPath = $uploadDir . $newFilename;
                
                if (move_uploaded_file($tmpName, $targetPath)) {
                    $uploadedImages[] = $newFilename;
                }
            }
        }
    }

    // Process Description
    $description = isset($_POST['description']) ? trim($_POST['description']) : '';

    // Create Metadata
    $itemData = [
        'id' => $itemId,
        'created_at' => $timestamp,
        'title' => 'Nowy Przedmiot (' . date('d.m.Y H:i') . ')', // Temporary title
        'description' => $description,
        'images' => $uploadedImages,
        'status' => 'researching', // Start in research mode
        'research_notes' => [],
        'value_estimate' => null
    ];

    // Save JSON
    $jsonPath = $dataDir . $itemId . '.json';
    file_put_contents($jsonPath, json_encode($itemData, JSON_PRETTY_PRINT));

    // Async Research (Initial Stub)
    // Run Python script in background to act as AI agent
    // Modified to use xvfb-run for Numista scraper compatibility
    $scriptPath = __DIR__ . '/scripts/research.py';
    $cmd = "nohup xvfb-run -a -s \"-screen 0 1920x1080x24\" python3 " . escapeshellarg($scriptPath) . " " . escapeshellarg($itemId) . " > /dev/null 2>&1 &";
    exec($cmd);

    // Redirect
    header('Location: index.php?status=success');
    exit;

} elseif ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_POST['action']) && $_POST['action'] === 'reanalyze') {
    
    $itemId = $_POST['id'] ?? '';
    // Security check: simple validation of ID format
    if (!preg_match('/^coin_[a-f0-9]+$/', $itemId)) {
        die("Invalid ID");
    }

    $jsonPath = $dataDir . $itemId . '.json';
    if (file_exists($jsonPath)) {
        // Load existing data
        $itemData = json_decode(file_get_contents($jsonPath), true);
        
        // Update status
        $itemData['status'] = 'researching';
        
        // Save back
        file_put_contents($jsonPath, json_encode($itemData, JSON_PRETTY_PRINT));

        // Trigger Python script again
        // Modified to use xvfb-run for Numista scraper compatibility
        $scriptPath = __DIR__ . '/scripts/research.py';
        $cmd = "nohup xvfb-run -a -s \"-screen 0 1920x1080x24\" python3 " . escapeshellarg($scriptPath) . " " . escapeshellarg($itemId) . " > /dev/null 2>&1 &";
        exec($cmd);

        // Redirect back to view
        header("Location: view.php?id=$itemId&status=restarted");
        exit;
    } else {
        die("Item not found");
    }

} else {
    echo "Nieprawidłowe żądanie.";
}
?>