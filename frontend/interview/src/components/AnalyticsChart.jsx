import React from 'react';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';
import './AnalyticsChart.css';

const AnalyticsChart = ({ data, type = 'line', title, height = 300 }) => {
  const renderChart = () => {
    switch (type) {
      case 'area':
        return (
          <AreaChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Area
              type="monotone"
              dataKey="focus"
              stroke="#8884d8"
              fill="#8884d8"
              name="Focus Score"
            />
            <Area
              type="monotone"
              dataKey="engagement"
              stroke="#82ca9d"
              fill="#82ca9d"
              name="Engagement"
            />
          </AreaChart>
        );

      case 'bar':
        return (
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Bar dataKey="focus" fill="#8884d8" name="Focus Score" />
            <Bar dataKey="blinkRate" fill="#82ca9d" name="Blink Rate" />
          </BarChart>
        );

      default:
        return (
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line
              type="monotone"
              dataKey="focus"
              stroke="#8884d8"
              activeDot={{ r: 8 }}
              name="Focus Score"
            />
            <Line
              type="monotone"
              dataKey="engagement"
              stroke="#82ca9d"
              name="Engagement"
            />
            <Line
              type="monotone"
              dataKey="attention"
              stroke="#ffc658"
              name="Attention"
            />
          </LineChart>
        );
    }
  };

  return (
    <div className="analytics-chart">
      {title && <h4 className="chart-title">{title}</h4>}
      <ResponsiveContainer width="100%" height={height}>
        {renderChart()}
      </ResponsiveContainer>
    </div>
  );
};

export default AnalyticsChart;