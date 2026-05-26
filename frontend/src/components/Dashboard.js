import React from 'react';
import { Card, Col, Row, Spin, Statistic, Table, Tag } from 'antd';

const Dashboard = ({ data, loading }) => {
  const columns = [
    { title: 'SKU', dataIndex: 'sku_code', key: 'sku_code' },
    { title: '名称', dataIndex: 'name', key: 'name' },
    { title: '当前库存', dataIndex: 'current_stock', key: 'current_stock' },
    { title: '在途', dataIndex: 'in_transit_qty', key: 'in_transit_qty' },
    { title: '安全库存', dataIndex: 'safety_stock', key: 'safety_stock' },
  ];

  return (
    <Spin spinning={loading}>
      <Row gutter={[16, 16]}>
        {data?.store_name && (
          <Col span={24}>
            <Tag color="blue">{data.store_name} ({data.store_code})</Tag>
          </Col>
        )}
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic title="库存周转率" value={data?.inventory_turnover_rate ?? '-'} suffix="次/月" />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic title="缺货率" value={data?.stockout_rate ?? '-'} suffix="%" />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic title="原材料种类" value={data?.total_materials ?? 0} />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic title="库存总价值" value={data?.total_stock_value ?? 0} prefix="¥" precision={2} />
          </Card>
        </Col>
      </Row>

      <Card title="库存概览" style={{ marginTop: 16 }}>
        <Table
          rowKey="sku_code"
          columns={columns}
          dataSource={data?.materials_summary || []}
          pagination={false}
          size="small"
        />
      </Card>
    </Spin>
  );
};

export default Dashboard;
