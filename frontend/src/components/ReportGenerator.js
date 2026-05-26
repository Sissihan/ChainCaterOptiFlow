import React, { useState } from 'react';
import { Button, Card, message } from 'antd';
import { DownloadOutlined } from '@ant-design/icons';
import { generateReport } from '../services/api';

const ReportGenerator = ({ modelResults, storeCode }) => {
  const [loading, setLoading] = useState(false);

  const handleDownload = async () => {
    setLoading(true);
    try {
      const results = modelResults?.results || [];
      const blob = await generateReport(results);
      const url = window.URL.createObjectURL(new Blob([blob], { type: 'application/pdf' }));
      const link = document.createElement('a');
      link.href = url;
      link.download = `optiflow_${storeCode || 'report'}_${Date.now()}.pdf`;
      link.click();
      window.URL.revokeObjectURL(url);
      message.success('报告已生成');
    } catch (err) {
      message.error('报告生成失败，请先运行订货模型');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card title="订货分析报告">
      <p>基于最新模型运行结果，导出 PDF 格式的采购建议与分析说明。</p>
      <Button type="primary" icon={<DownloadOutlined />} loading={loading} onClick={handleDownload}>
        导出 PDF 报告
      </Button>
    </Card>
  );
};

export default ReportGenerator;
