<?php
// Generado por la plantilla. Envía el formulario de contacto por correo.
$destino = "ioliverarom@gmail.com";
$negocio = "Barro y Fuego";
$remitente = 'no-responder@orderly-gray-grouse-60.hostingersite.com';

function limpiar($v) { return trim(str_replace(["\r", "\n"], ' ', strip_tags($v ?? ''))); }

if ($_SERVER['REQUEST_METHOD'] !== 'POST' || $destino === '') { header('Location: /contacto/'); exit; }
if (!empty($_POST['sitio_web'])) { header('Location: /gracias/'); exit; }  // trampa para robots

$nombre   = limpiar($_POST['nombre'] ?? '');
$correo   = filter_var(trim($_POST['correo'] ?? ''), FILTER_VALIDATE_EMAIL);
$telefono = limpiar($_POST['telefono'] ?? '');
$interes  = limpiar($_POST['interes'] ?? '');
$mensaje  = trim(strip_tags($_POST['mensaje'] ?? ''));
$acepto   = ($_POST['acepto'] ?? '') === 'si';

if ($nombre === '' || !$correo || $mensaje === '' || !$acepto || mb_strlen($mensaje) > 5000) {
  header('Location: /contacto/?error=1'); exit;
}

$asunto = "Nueva solicitud desde el sitio de $negocio";
$cuerpo = "Nombre: $nombre\nCorreo: $correo\nTeléfono: $telefono\nInterés: $interes\n\nMensaje:\n$mensaje\n";
$cabeceras = "From: $negocio <$remitente>\r\nReply-To: $correo\r\nContent-Type: text/plain; charset=UTF-8";

if (mail($destino, '=?UTF-8?B?' . base64_encode($asunto) . '?=', $cuerpo, $cabeceras)) {
  header('Location: /gracias/');
} else {
  header('Location: /contacto/?error=1');
}
exit;
