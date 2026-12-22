/**
 * Minimal Apps Script webhook: appends a JSON array of lead rows to the sheet.
 * Deploy as a web app ("Execute as: me") and POST to the /exec URL.
 * Demonstration code, no authentication layer; put a shared secret in the
 * request and check it before writing anything real.
 */
function doPost(e) {
  var expected = 'REPLACE_WITH_SHARED_SECRET';
  var payload = JSON.parse(e.postData.contents);
  if (payload.secret !== expected) {
    return ContentService.createTextOutput('forbidden');
  }
  var sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('Leads');
  var header = sheet.getRange(1, 1, 1, sheet.getLastColumn()).getValues()[0];
  payload.rows.forEach(function (row) {
    var values = header.map(function (column) { return row[column] || ''; });
    sheet.appendRow(values);
  });
  return ContentService.createTextOutput('appended ' + payload.rows.length);
}
