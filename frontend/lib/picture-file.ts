/** Hands a finished picture to the phone's share sheet, the clipboard or the downloads folder. */

export const asFile = (picture: Blob, name: string) => new File([picture], name, { type: "image/png" });

export const canShare = (file = asFile(new Blob([""]), "picture.png")) => Boolean(navigator.canShare?.({ files: [file] }));
export const canCopy = () => typeof ClipboardItem !== "undefined" && Boolean(navigator.clipboard?.write);

/** False when they closed the share sheet without sending. */
export async function share(file: File, text?: string): Promise<boolean> {
  try {
    await navigator.share({ files: [file], text });
    return true;
  } catch (error) {
    if ((error as Error).name === "AbortError") return false;
    throw error;
  }
}

export const copy = (picture: Blob) => navigator.clipboard.write([new ClipboardItem({ "image/png": picture })]);

export function download(file: File) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = file.name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
