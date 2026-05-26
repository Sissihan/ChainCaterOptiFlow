import React, { useMemo } from 'react';
import { Alert, Card, Empty, List, Tag } from 'antd';

const InventoryAlert = ({ modelResults, materials }) => {
  const alerts = useMemo(() => {
    if (modelResults?.alerts?.length) {
      return modelResults.alerts;
    }
    return (materials || [])
      .filter((m) => m.current_stock + m.in_transit_qty <= m.safety_stock)
      .map((m) => ({
        sku_code: m.sku_code,
        name: m.name,
        level: m.current_stock + m.in_transit_qty <= m.safety_stock * 0.5 ? 'critical' : 'warning',
        message: `可用库存 ${m.current_stock + m.in_transit_qty}，低于安全库存 ${m.safety_stock}`,
      }));
  }, [modelResults, materials]);

  return (
    <Card title="库存预警监控">
      {alerts.length === 0 ? (
        <Empty description="当前无库存预警，所有物料处于安全水平" />
      ) : (
        <List
          dataSource={alerts}
          renderItem={(item) => (
            <List.Item>
              <Alert
                style={{ width: '100%' }}
                type={item.level === 'critical' ? 'error' : 'warning'}
                message={
                  <>
                    {item.name} ({item.sku_code}){' '}
                    <Tag color={item.level === 'critical' ? 'red' : 'orange'}>{item.level}</Tag>
                  </>
                }
                description={item.message}
                showIcon
              />
            </List.Item>
          )}
        />
      )}
    </Card>
  );
};

export default InventoryAlert;
