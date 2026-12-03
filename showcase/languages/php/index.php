<?php
declare(strict_types=1);
function artifactName(string $app, int $build): string {
    $slug = trim((string) preg_replace('/[^a-z0-9]+/', '-', strtolower($app)), '-');
    return $slug . '-' . $build . '.apk';
}
echo 'BuildAPK · ' . artifactName('Tein Demo', 1) . PHP_EOL;
