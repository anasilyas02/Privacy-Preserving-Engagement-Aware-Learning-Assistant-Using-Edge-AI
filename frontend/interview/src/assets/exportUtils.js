// Utility functions for data export

export const exportToJSON = (data, filename) => {
  try {
    const jsonString = JSON.stringify(data, null, 2);
    const blob = new Blob([jsonString], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename || `export-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    return true;
  } catch (error) {
    console.error('JSON export failed:', error);
    return false;
  }
};

export const exportToCSV = (data, filename) => {
  try {
    if (!data || data.length === 0) return false;
    
    // Get headers from first object
    const headers = Object.keys(data[0]);
    
    // Create CSV rows
    const csvRows = [];
    csvRows.push(headers.join(','));
    
    // Add data rows
    for (const row of data) {
      const values = headers.map(header => {
        const value = row[header];
        // Handle strings with commas
        return typeof value === 'string' && value.includes(',') 
          ? `"${value}"` 
          : value;
      });
      csvRows.push(values.join(','));
    }
    
    const csvString = csvRows.join('\n');
    const blob = new Blob([csvString], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename || `export-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    return true;
  } catch (error) {
    console.error('CSV export failed:', error);
    return false;
  }
};

export const exportToPDF = async (data, filename) => {
  // Note: This would require additional libraries like jsPDF
  // For now, we'll just show a message
  console.log('PDF export requires additional libraries');
  return false;
};

export const formatSessionData = (sessionData, stats, warnings) => {
  return {
    exportDate: new Date().toISOString(),
    sessionInfo: {
      duration: stats.sessionDuration,
      averageFocus: stats.avgFocus,
      peakFocus: stats.peakFocus,
      lowestFocus: stats.lowestFocus,
      totalWarnings: stats.totalWarnings
    },
    metrics: sessionData.timestamps.map((time, index) => ({
      timestamp: time,
      focusScore: sessionData.focusScores[index],
      engagementLevel: sessionData.engagementLevels[index],
      blinkRate: sessionData.blinkRates[index],
      headMovement: sessionData.headMovements[index],
      audioLevel: sessionData.audioLevels?.[index]
    })),
    warnings: warnings.map(w => ({
      message: w.message,
      type: w.type,
      timestamp: w.timestamp || new Date().toISOString()
    }))
  };
};