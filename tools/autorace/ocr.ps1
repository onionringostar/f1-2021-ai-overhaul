param([string]$path)
# Windows built-in OCR (Windows.Media.Ocr). Prints one line per text line: x<TAB>y<TAB>w<TAB>h<TAB>text
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
$asTask=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
function Await($op,$t){$task=$asTask.MakeGenericMethod($t).Invoke($null,@($op));$task.Wait();$task.Result}
$f=Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
$st=Await ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$dec=Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($st)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bmp=Await ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$eng=[Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('en-US'))
if(-not $eng){ $eng=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
$r=Await ($eng.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
$st.Dispose()
foreach($l in $r.Lines){
  $x1=1e9;$y1=1e9;$x2=0;$y2=0
  foreach($w in $l.Words){ $b=$w.BoundingRect; $x1=[Math]::Min($x1,$b.X); $y1=[Math]::Min($y1,$b.Y); $x2=[Math]::Max($x2,$b.X+$b.Width); $y2=[Math]::Max($y2,$b.Y+$b.Height) }
  "{0}`t{1}`t{2}`t{3}`t{4}" -f [int]$x1,[int]$y1,[int]($x2-$x1),[int]($y2-$y1),$l.Text
}
