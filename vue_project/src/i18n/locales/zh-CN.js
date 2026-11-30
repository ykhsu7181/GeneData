const zhCN = {
  common: {
    goHome: '返回首页'
  },
  messages: {
    languageChanged: '语言已切换'
  },
  nav: {
    home: '首页',
    codonw: 'CodonW'
  },
  page: {
    home: {
      subtitle: '通用科研数据仓库'
    },
    transition: {
      title: '新数据仓库正在建设',
      description: '旧科研对象和数据查询入口已经退出。正式的数据资产检索与管理界面将在后续阶段完成后开放。',
      codonwToolLink: '打开 CodonW 工具'
    },
    codonw: {
      title: 'CodonW', refreshData: '刷新数据', aboutCodonW: '关于 CodonW', description: 'CodonW 是一个用于分析密码子使用偏好性的工具。支持大文件分析（最大10GB），可以计算各种密码子使用指标，包括：',
      codonUsageFrequency: '密码子使用频率 (Codon Usage Frequency)', effectiveNumberOfCodons: '有效密码子数 (Effective Number of Codons, ENC)', codonAdaptationIndex: '密码子适应指数 (Codon Adaptation Index, CAI)', codonBiasIndex: '密码子偏好指数 (Codon Bias Index, CBI)', gcContentAnalysis: 'GC含量分析',
      selectAnalysisType: '选择分析方式', genomicAnalysis: '基因组分析', genomicAnalysisDesc: '上传基因组文件(.fasta)和注释文件(.gff)，自动提取CDS序列进行分析', cdsAnalysis: 'CDS序列分析', cdsAnalysisDesc: '直接上传CDS序列文件(.fasta)进行分析',
      genomicFileUpload: '基因组分析 - 文件上传', genomeFile: '基因组文件 (.fasta)', annotationFile: '注释文件 (.gff)', required: '*', dragGenomeFile: '将基因组文件拖拽到此处，或', clickUpload: '点击上传', genomeFileFormats: '支持 .fasta, .fa, .fas, .fna 格式，文件大小不超过 10GB', dragAnnotationFile: '将注释文件拖拽到此处，或', annotationFileFormats: '支持 .gff, .gff3 格式，文件大小不超过 10GB', startGenomicAnalysis: '开始基因组分析', clearFiles: '清空文件',
      cdsFileUpload: 'CDS序列分析 - 文件上传', dragCdsFile: '将CDS文件拖拽到此处，或', cdsFileFormats: '支持 .fasta, .fa, .fas, .fna, .txt 格式，文件大小不超过 10GB', startCdsAnalysis: '开始CDS分析', analysisProgress: '分析进度', analysisHistory: '分析历史', historyTooltip: '任务记录和结果文件会在创建7天后自动删除，请及时下载重要结果！', refresh: '刷新',
      taskId: '任务ID', fileName: '文件名', status: '状态', submitTime: '提交时间', completionTime: '完成时间', operations: '操作', downloadResults: '下载结果', delete: '删除', statusPending: '等待中', statusRunning: '分析中', statusCompleted: '已完成', statusFailed: '失败',
      newFileReplaced: '新文件已替换之前的{type}文件', genomeFileType: '基因组', annotationFileType: '注释', cdsFileType: 'CDS', uploadGenomeFileError: '请上传FASTA格式的基因组文件！', uploadAnnotationFileError: '请上传GFF格式的注释文件！', uploadCdsFileError: '请上传FASTA格式的CDS文件！', fileSizeError: '文件大小不能超过10GB！', uploadBothFilesWarning: '请上传基因组文件和注释文件', selectCdsFileWarning: '请先选择CDS文件', uploadFailedError: '文件上传失败',
      analysisStarted: '分析中...', analysisCompleted: '分析完成！', analysisFailed: '分析失败: {message}', genomicAnalysisStarted: '基因组分析已开始，正在提取CDS序列...', cdsAnalysisStarted: 'CDS分析已开始，正在进行密码子使用分析...', uploadSuccessGenomicAnalysis: '文件上传成功，开始基因组分析', uploadSuccessCdsAnalysis: '文件上传成功，开始CDS分析', serverResponseError: '服务器响应格式错误', getHistoryFailed: '获取分析历史失败', downloadSuccess: '结果下载成功', downloadFailed: '下载失败',
      confirmDelete: '确定要删除这个分析任务吗？此操作不可恢复。', confirmDeleteTitle: '确认删除', confirm: '确定', cancel: '取消', deleteSuccess: '删除成功', deleteNoPermission: '无权限删除此任务', deleteFailed: '删除失败'
    }
  }
}

export default zhCN
