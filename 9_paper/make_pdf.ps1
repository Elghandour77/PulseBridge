# Convert the manuscript .docx to PDF with Microsoft Word (run after build_paper.py).
$docx = Join-Path $PSScriptRoot "out\PulseBridge_Manuscript.docx"
$pdf = $docx -replace '\.docx$', '.pdf'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $doc = $word.Documents.Open($docx, $false, $true)
    $doc.SaveAs([ref]$pdf, [ref]17)
    "pages: " + $doc.ComputeStatistics(2)
    $doc.Close([ref]0)
} finally { $word.Quit() }
