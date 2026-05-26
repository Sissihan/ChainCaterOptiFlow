import React, { useState } from 'react';
import { Button, Card, Form, Input, Typography, message } from 'antd';
import { LockOutlined, UserOutlined } from '@ant-design/icons';
import { useAuth } from '../context/AuthContext';

const { Title, Paragraph, Text } = Typography;

const DEMO_ACCOUNTS = [
  { username: 'admin', password: 'Admin@123', desc: '管理员 — 全部门店' },
  { username: 'buyer', password: 'Buyer@123', desc: '采购经理 — 全部门店' },
  { username: 'store001', password: 'Store@123', desc: '店长 — 浦东旗舰店' },
];

const Login = () => {
  const { login } = useAuth();
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();

  const handleSubmit = async (values) => {
    setLoading(true);
    try {
      await login(values.username, values.password);
      message.success('登录成功');
    } catch (err) {
      message.error(err.response?.data?.error || '登录失败');
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = (account) => {
    form.setFieldsValue({ username: account.username, password: account.password });
  };

  return (
    <div className="login-page">
      <Card className="login-card" bordered={false}>
        <Title level={3} style={{ textAlign: 'center', marginBottom: 8 }}>
          ChainCater OptiFlow
        </Title>
        <Paragraph type="secondary" style={{ textAlign: 'center' }}>
          连锁餐饮订货优化流
        </Paragraph>

        <Form form={form} layout="vertical" onFinish={handleSubmit} size="large">
          <Form.Item
            name="username"
            rules={[{ required: true, message: '请输入用户名' }]}
          >
            <Input prefix={<UserOutlined />} placeholder="用户名" />
          </Form.Item>
          <Form.Item
            name="password"
            rules={[{ required: true, message: '请输入密码' }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder="密码" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              登录
            </Button>
          </Form.Item>
        </Form>

        <Paragraph type="secondary" style={{ fontSize: 12, marginBottom: 8 }}>
          演示账号（点击快速填入）：
        </Paragraph>
        {DEMO_ACCOUNTS.map((a) => (
          <div key={a.username} style={{ marginBottom: 6 }}>
            <Button type="link" size="small" onClick={() => fillDemo(a)} style={{ padding: 0 }}>
              {a.username}
            </Button>
            <Text type="secondary" style={{ fontSize: 12 }}> — {a.desc}</Text>
          </div>
        ))}
      </Card>
    </div>
  );
};

export default Login;
