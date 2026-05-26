import React, { useCallback, useEffect, useState } from 'react';
import { Layout, Select, Space, Spin, Tabs, Typography, message, Button } from 'antd';
import {
  DashboardOutlined,
  ShoppingCartOutlined,
  AlertOutlined,
  FileTextOutlined,
  LogoutOutlined,
  ShopOutlined,
} from '@ant-design/icons';
import { AuthProvider, useAuth } from './context/AuthContext';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import OrderRecommendation from './components/OrderRecommendation';
import InventoryAlert from './components/InventoryAlert';
import ReportGenerator from './components/ReportGenerator';
import { fetchDashboard, fetchMaterials } from './services/api';

const { Header, Content } = Layout;
const { Title, Text } = Typography;

function MainApp() {
  const { user, stores, currentStore, setCurrentStore, logout } = useAuth();
  const [dashboardData, setDashboardData] = useState(null);
  const [materials, setMaterials] = useState([]);
  const [modelResults, setModelResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const loadBaseData = useCallback(async () => {
    if (!currentStore) return;
    setLoading(true);
    try {
      const [dash, mats] = await Promise.all([fetchDashboard(), fetchMaterials()]);
      setDashboardData(dash);
      setMaterials(mats);
    } catch (err) {
      const msg = err.response?.data?.error || '加载数据失败';
      message.error(msg);
    } finally {
      setLoading(false);
    }
  }, [currentStore]);

  useEffect(() => {
    loadBaseData();
  }, [loadBaseData]);

  const tabItems = [
    {
      key: 'dashboard',
      label: (
        <span>
          <DashboardOutlined /> 数据看板
        </span>
      ),
      children: <Dashboard data={dashboardData} loading={loading} />,
    },
    {
      key: 'order',
      label: (
        <span>
          <ShoppingCartOutlined /> 订货建议
        </span>
      ),
      children: (
        <OrderRecommendation
          materials={materials}
          storeCode={currentStore?.store_code}
          onModelComplete={(results) => {
            setModelResults(results);
            loadBaseData();
          }}
        />
      ),
    },
    {
      key: 'alert',
      label: (
        <span>
          <AlertOutlined /> 库存预警
        </span>
      ),
      children: <InventoryAlert modelResults={modelResults} materials={materials} />,
    },
    {
      key: 'report',
      label: (
        <span>
          <FileTextOutlined /> 报告生成
        </span>
      ),
      children: <ReportGenerator modelResults={modelResults} storeCode={currentStore?.store_code} />,
    },
  ];

  return (
    <Layout>
      <Header className="app-header">
        <div className="app-logo">ChainCater OptiFlow</div>
        <Space size="middle">
          {stores.length > 0 && (
            <Select
              value={currentStore?.store_code}
              onChange={setCurrentStore}
              style={{ width: 220 }}
              placeholder="选择门店"
              suffixIcon={<ShopOutlined />}
              options={stores.map((s) => ({
                label: `${s.name} (${s.store_code})`,
                value: s.store_code,
              }))}
            />
          )}
          <Text style={{ color: 'rgba(255,255,255,0.85)' }}>
            {user?.display_name} ({user?.role})
          </Text>
          <Button type="text" icon={<LogoutOutlined />} onClick={logout} style={{ color: '#fff' }}>
            退出
          </Button>
        </Space>
      </Header>
      <Content className="app-content">
        {!currentStore ? (
          <div style={{ textAlign: 'center', padding: 80 }}>
            <ShopOutlined style={{ fontSize: 48, color: '#1677ff' }} />
            <Title level={4} style={{ marginTop: 16 }}>
              请先选择门店
            </Title>
            <Text type="secondary">在顶部下拉框中选择要管理的门店</Text>
          </div>
        ) : (
          <>
            <Title level={4} style={{ marginTop: 0 }}>
              {currentStore.name} — 供应链智能优化
            </Title>
            <Tabs defaultActiveKey="dashboard" items={tabItems} />
          </>
        )}
      </Content>
    </Layout>
  );
}

function AppRoot() {
  const { isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="login-page">
        <Spin size="large" />
      </div>
    );
  }

  return isAuthenticated ? <MainApp /> : <Login />;
}

function App() {
  return (
    <AuthProvider>
      <AppRoot />
    </AuthProvider>
  );
}

export default App;
