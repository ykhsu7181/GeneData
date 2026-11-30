const enUS = {
  common: {
    goHome: 'Go home'
  },
  messages: {
    languageChanged: 'Language changed'
  },
  nav: {
    home: 'Home',
    codonw: 'CodonW'
  },
  page: {
    home: {
      subtitle: 'General Research Data Warehouse'
    },
    transition: {
      title: 'The new data warehouse is under construction',
      description: 'Legacy scientific-object and data-query entry points have been retired. The formal data-asset search and management interface will open in a later phase.',
      codonwToolLink: 'Open the CodonW tool'
    },
    codonw: {
      title: 'CodonW', refreshData: 'Refresh Data', aboutCodonW: 'About CodonW', description: 'CodonW is a tool for analyzing codon usage bias. Supports large file analysis (up to 10GB) and can calculate various codon usage indicators, including:',
      codonUsageFrequency: 'Codon Usage Frequency', effectiveNumberOfCodons: 'Effective Number of Codons (ENC)', codonAdaptationIndex: 'Codon Adaptation Index (CAI)', codonBiasIndex: 'Codon Bias Index (CBI)', gcContentAnalysis: 'GC Content Analysis',
      selectAnalysisType: 'Select Analysis Type', genomicAnalysis: 'Genomic Analysis', genomicAnalysisDesc: 'Upload genome file (.fasta) and annotation file (.gff), automatically extract CDS sequences for analysis', cdsAnalysis: 'CDS Sequence Analysis', cdsAnalysisDesc: 'Directly upload CDS sequence file (.fasta) for analysis',
      genomicFileUpload: 'Genomic Analysis - File Upload', genomeFile: 'Genome File (.fasta)', annotationFile: 'Annotation File (.gff)', required: '*', dragGenomeFile: 'Drag genome file here, or ', clickUpload: 'click to upload', genomeFileFormats: 'Supports .fasta, .fa, .fas, .fna formats, file size up to 10GB', dragAnnotationFile: 'Drag annotation file here, or ', annotationFileFormats: 'Supports .gff, .gff3 formats, file size up to 10GB', startGenomicAnalysis: 'Start Genomic Analysis', clearFiles: 'Clear Files',
      cdsFileUpload: 'CDS Sequence Analysis - File Upload', dragCdsFile: 'Drag CDS file here, or ', cdsFileFormats: 'Supports .fasta, .fa, .fas, .fna, .txt formats, file size up to 10GB', startCdsAnalysis: 'Start CDS Analysis', analysisProgress: 'Analysis Progress', analysisHistory: 'Analysis History', historyTooltip: 'Task records and result files will be automatically deleted 7 days after creation. Please download important results in time!', refresh: 'Refresh',
      taskId: 'Task ID', fileName: 'File Name', status: 'Status', submitTime: 'Submit Time', completionTime: 'Completion Time', operations: 'Operations', downloadResults: 'Download Results', delete: 'Delete', statusPending: 'Pending', statusRunning: 'Running', statusCompleted: 'Completed', statusFailed: 'Failed',
      newFileReplaced: 'New file has replaced the previous {type} file', genomeFileType: 'genome', annotationFileType: 'annotation', cdsFileType: 'CDS', uploadGenomeFileError: 'Please upload a FASTA format genome file!', uploadAnnotationFileError: 'Please upload a GFF format annotation file!', uploadCdsFileError: 'Please upload a FASTA format CDS file!', fileSizeError: 'File size cannot exceed 10GB!', uploadBothFilesWarning: 'Please upload both genome file and annotation file', selectCdsFileWarning: 'Please select a CDS file first', uploadFailedError: 'File upload failed',
      analysisStarted: 'Analyzing...', analysisCompleted: 'Analysis completed!', analysisFailed: 'Analysis failed: {message}', genomicAnalysisStarted: 'Genomic analysis started, extracting CDS sequences...', cdsAnalysisStarted: 'CDS analysis started, performing codon usage analysis...', uploadSuccessGenomicAnalysis: 'File upload successful, starting genomic analysis', uploadSuccessCdsAnalysis: 'File upload successful, starting CDS analysis', serverResponseError: 'Server response format error', getHistoryFailed: 'Failed to get analysis history', downloadSuccess: 'Results downloaded successfully', downloadFailed: 'Download failed',
      confirmDelete: 'Are you sure you want to delete this analysis task? This operation cannot be undone.', confirmDeleteTitle: 'Confirm Delete', confirm: 'Confirm', cancel: 'Cancel', deleteSuccess: 'Deleted successfully', deleteNoPermission: 'No permission to delete this task', deleteFailed: 'Delete failed'
    }
  }
}

export default enUS
