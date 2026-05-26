/**
 * OrderRecommendation.js
 * 订货建议模块：参数输入表单 + 模型运行 + 结果展示
 */
import React, { useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Divider,
  Form,
  InputNumber,
  Row,
  Select,
  Space,
  Spin,
  Table,
  Tag,
  Typography,
  Upload,
  message,
} from 'antd';
import { PlayCircleOutlined, UploadOutlined } from '@ant-design/icons';
import { runModel, uploadSalesData } from '../services/api';

const { Title, Paragraph, Text } = Typography;

const ALERT_COLOR = {
  normal: 'green',
  warning: 'orange',
  critical: 'red',
};

const OrderRecommendation = ({ materials = [], storeCode, onModelComplete }) => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [results, setResults] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [selectedSkus, setSelectedSkus] = useState([]);

  useEffect(() => {
    if (materials.length > 0) {
      form.setFieldsValue({
        horizon_days: 7,
        service_level: 0.95,
        lead_time_days: materials[0]?.supplier_lead_time_days ?? 3,
        safety_stock: materials[0]?.safety_stock ?? 20,
        max_warehouse_capacity: materials[0]?.max_warehouse_capacity ?? 200,
        in_transit_qty: materials[0]?.in_transit_qty ?? 0,
        current_stock: materials[0]?.current_stock ?? 0,
      });
      setSelectedSkus(materials.map((m) => m.sku_code));
    }
  }, [materials, form]);

  const handleUpload = async (file) => {
    setUploading(true);
    try {
      const res = await uploadSalesData(file);
      message.success(`上传成功：导入 ${res.imported_rows} 条记录`);
    } catch (err) {
      message.error(err.response?.data?.error || '上传失败');
    } finally {
      setUploading(false);
    }
    return false;
  };

  const handleRunModel = async () => {
    try {
      const values = await form.validateFields();
      setLoading(true);

      const materialOverrides = selectedSkus.map((sku) => {
        const base = materials.find((m) => m.sku_code === sku) || {};
        return {
          sku_code: sku,
          lead_time_days: values.lead_time_days,
          safety_stock: values.safety_stock,
          max_warehouse_capacity: values.max_warehouse_capacity,
          in_transit_qty: values.in_transit_qty ?? base.in_transit_qty,
          current_stock: values.current_stock ?? base.current_stock,
        };
      });

      const payload = {
        horizon_days: values.horizon_days,
        service_level: values.service_level,
        materials: materialOverrides,
      };

      const data = await runModel(payload);
      setResults(data.results || []);
      setAlerts(data.alerts || []);
      onModelComplete?.(data);
      message.success('订货模型运行完成');
    } catch (err) {
      if (err.errorFields) return;
      message.error(err.response?.data?.error || '模型运行失败');
    } finally {
      setLoading(false);
    }
  };

  const resultColumns = [
    { title: 'SKU', dataIndex: 'sku_code', key: 'sku_code', width: 100 },
    { title: '原材料', dataIndex: 'name', key: 'name' },
    {
      title: '可用库存',
      dataIndex: 'available_stock',
      key: 'available_stock',
      render: (v) => `${v}`,
    },
    {
      title: '再订货点',
      dataIndex: 'reorder_point',
      key: 'reorder_point',
    },
    {
      title: '建议订货量',
      dataIndex: 'optimal_order_qty',
      key: 'optimal_order_qty',
      render: (v, record) =>
        record.should_order ? (
          <Text strong type="danger">
            {v}
          </Text>
        ) : (
          <Text type="secondary">0（无需补货）</Text>
        ),
    },
    {
      title: '周预测需求',
      dataIndex: 'forecast_weekly_demand',
      key: 'forecast_weekly_demand',
    },
    {
      title: '预警',
      dataIndex: 'alert_level',
      key: 'alert_level',
      render: (level, record) => (
        <Tag color={ALERT_COLOR[level] || 'default'}>{record.alert_message}</Tag>
      ),
    },
    {
      title: '决策依据',
      dataIndex: 'reasoning',
      key: 'reasoning',
      ellipsis: true,
    },
  ];

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={10}>
          <Card title={`数据导入${storeCode ? ` — ${storeCode}` : ''}`} bordered={false}>
            <Upload beforeUpload={handleUpload} accept=".csv" showUploadList={false}>
              <Button icon={<UploadOutlined />} loading={uploading}>
                上传历史销售 CSV
              </Button>
            </Upload>
            <Paragraph type="secondary" style={{ marginTop: 12, marginBottom: 0 }}>
              CSV 需包含 sku_code, sale_date, quantity 列。系统将自动清洗异常值并填补缺失值。
            </Paragraph>
          </Card>

          <Card title="模型参数设置" bordered={false} style={{ marginTop: 16 }}>
            <Form form={form} layout="vertical" initialValues={{ horizon_days: 7, service_level: 0.95 }}>
              <Form.Item label="参与计算的原材料" required>
                <Select
                  mode="multiple"
                  value={selectedSkus}
                  onChange={setSelectedSkus}
                  options={materials.map((m) => ({
                    label: `${m.sku_code} - ${m.name}`,
                    value: m.sku_code,
                  }))}
                  placeholder="选择 SKU"
                />
              </Form.Item>

              <Row gutter={12}>
                <Col span={12}>
                  <Form.Item
                    name="horizon_days"
                    label="预测周期（天）"
                    rules={[{ required: true, message: '请输入预测周期' }]}
                  >
                    <InputNumber min={1} max={30} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="service_level"
                    label="目标服务水平"
                    rules={[{ required: true }]}
                  >
                    <Select
                      options={[
                        { label: '90%', value: 0.9 },
                        { label: '95%', value: 0.95 },
                        { label: '99%', value: 0.99 },
                      ]}
                    />
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={12}>
                <Col span={12}>
                  <Form.Item
                    name="lead_time_days"
                    label="供应商交货周期（天）"
                    rules={[{ required: true }]}
                  >
                    <InputNumber min={1} max={30} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="safety_stock"
                    label="安全库存水平"
                    rules={[{ required: true }]}
                  >
                    <InputNumber min={0} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={12}>
                <Col span={12}>
                  <Form.Item name="current_stock" label="当前库存（覆盖值，可选）">
                    <InputNumber min={0} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item name="in_transit_qty" label="在途数量（覆盖值，可选）">
                    <InputNumber min={0} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
              </Row>

              <Form.Item
                name="max_warehouse_capacity"
                label="仓库最大容量"
                rules={[{ required: true }]}
              >
                <InputNumber min={1} style={{ width: '100%' }} />
              </Form.Item>

              <Space>
                <Button
                  type="primary"
                  icon={<PlayCircleOutlined />}
                  loading={loading}
                  onClick={handleRunModel}
                >
                  生成本周订货建议
                </Button>
              </Space>
            </Form>
          </Card>
        </Col>

        <Col xs={24} lg={14}>
          <Card title="订货建议结果" bordered={false}>
            <Spin spinning={loading}>
              {alerts.length > 0 && (
                <>
                  {alerts.map((a) => (
                    <Alert
                      key={a.sku_code}
                      type={a.level === 'critical' ? 'error' : 'warning'}
                      message={`${a.name} (${a.sku_code})`}
                      description={a.message}
                      showIcon
                      style={{ marginBottom: 8 }}
                    />
                  ))}
                  <Divider />
                </>
              )}

              {results.length === 0 ? (
                <Paragraph type="secondary">
                  设置参数后点击「生成本周订货建议」，系统将结合在途货物、交期与仓库容量计算最优订货量。
                </Paragraph>
              ) : (
                <>
                  <Title level={5}>采购建议清单</Title>
                  <Table
                    rowKey="sku_code"
                    columns={resultColumns}
                    dataSource={results}
                    pagination={false}
                    size="small"
                    scroll={{ x: 900 }}
                  />
                </>
              )}
            </Spin>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default OrderRecommendation;
