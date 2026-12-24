// Shrink photos in the browser before uploading them (plan D7): faster uploads
// from the phone and far below the 10 MB limit. Falls back to the original file.

const MAX_SIDE = 1600
const QUALITY = 0.85

function jpegName(name) {
  return `${(name || 'foto').replace(/\.[^.]+$/, '')}.jpg`
}

export async function shrinkImage(file, maxSide = MAX_SIDE) {
  if (typeof createImageBitmap !== 'function' || typeof document === 'undefined') return file
  try {
    const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' })
    const scale = Math.min(1, maxSide / Math.max(bitmap.width, bitmap.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(bitmap.width * scale)
    canvas.height = Math.round(bitmap.height * scale)
    const context = canvas.getContext('2d')
    if (!context) return file
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
    bitmap.close?.()
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', QUALITY))
    if (!blob || blob.size >= file.size) return file
    return new File([blob], jpegName(file.name), { type: 'image/jpeg' })
  } catch {
    return file
  }
}
