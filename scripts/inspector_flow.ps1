$ErrorActionPreference = 'Stop'
$base = 'http://127.0.0.1:8000'
$cli = '.local-tools/node_modules/@modelcontextprotocol/inspector/cli/build/cli.js'
$profile = '{"diet":"veg","allergens":["peanuts"],"city":"Bangalore","budget":500}'
$token = (Invoke-RestMethod -Uri "$base/api/eval/token" -Method Post -ContentType application/json -Body $profile).token
function Invoke-InspectorTool([string]$Tool,[hashtable]$Fields) {
  $options = @($cli,'--cli','--transport','http',"$base/mcp",'--header',"Authorization: Bearer $token",'--method','tools/call','--tool-name',$Tool)
  foreach($field in $Fields.Keys){$options += @('--tool-arg',"$field=$($Fields[$field])")}
  $raw = node @options
  if ($LASTEXITCODE) {throw "Inspector failed for $Tool"}
  $result = ($raw -join "`n" | ConvertFrom-Json).structuredContent
  if (!$result -or $result.error) {throw "Rejected $Tool"}
  Write-Host "$Tool passed"
  return $result
}
try {
  $dishes=(Invoke-InspectorTool search_restaurants @{spice=3}).dishes
  if ($dishes[0].dish_id -ne "d1") {throw 'Unexpected catalogue'}
  $null=Invoke-InspectorTool get_menu @{restaurant_id='r1'}
  $null=Invoke-InspectorTool add_to_cart @{dish_id='d1';quantity=1}
  $cart=Invoke-InspectorTool view_cart @{}
  if ($cart.total -ne 140) {throw 'Total mismatch'}
  $key=(Invoke-InspectorTool preview_order @{}).confirmation_id
  $order=Invoke-InspectorTool place_order @{confirmation_id=$key}
  $track=Invoke-InspectorTool track_order @{order_id=$order.order_id}
  $cancel=Invoke-InspectorTool cancel_order @{order_id=$order.order_id}
  if ($cancel.status -ne 'CANCELLED') {throw 'Cancellation failed'}
  Write-Host "Total INR $($cart.total), tracked $($track.status), final $($cancel.status)"
} finally {
  $null=Invoke-RestMethod -Method Post -Headers @{Authorization="Bearer $token"} -Uri "$base/api/logout"
}
